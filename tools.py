from kubernetes import client, config
try:
    config.load_incluster_config()
except:
    config.load_kube_config()

v1 = client.CoreV1Api()
apps_v1 = client.AppsV1Api()
batch_v1 = client.BatchV1Api()
networking_v1 = client.NetworkingV1Api()

# ---------- PODS - ALL NAMESPACES ----------

def get_pods(namespace="all"):
    """Get pods in ALL namespaces by default. Pass namespace name to filter. Use this first for any pod issue."""
    if namespace == "all":
        pods = v1.list_pod_for_all_namespaces()
    else:
        pods = v1.list_namespaced_pod(namespace)
    out = []
    for p in pods.items:
        restarts = sum(c.restart_count for c in p.status.container_statuses or [])
        out.append(f"{p.metadata.namespace}/{p.metadata.name} | {p.status.phase} | Node={p.spec.node_name} | Restarts={restarts}")
    return "\n".join(out) if out else "No pods found"

def describe_pod(pod_name, namespace="default"):
    """Describe a pod - needs namespace. If user gives only name, call get_pods first to find its namespace."""
    try:
        pod = v1.read_namespaced_pod(pod_name, namespace)
        events = v1.list_namespaced_event(namespace)
        out = f"Pod: {namespace}/{pod_name}\nPhase: {pod.status.phase}\nNode: {pod.spec.node_name}\nImage: {[c.image for c in pod.spec.containers]}\n\nEvents:\n"
        for e in events.items:
            if pod_name in e.involved_object.name:
                out += f"- {e.reason}: {e.message}\n"
        return out
    except Exception as e:
        return f"Error: {e}. Hint: Pod may be in different namespace, call get_pods to find it."

def get_pod_logs(pod_name, namespace="default"):
    """Get logs of a pod. Needs namespace - find it via get_pods first if unknown."""
    try:
        return v1.read_namespaced_pod_log(pod_name, namespace, tail_lines=100)
    except Exception as e:
        return f"Error getting logs: {e}. Hint: Check namespace with get_pods."

# ---------- NODES ----------

def get_nodes():
    """Get ALL nodes, status, pressures. Use for Node NotReady, cluster health."""
    nodes = v1.list_node()
    out = []
    for n in nodes.items:
        conds = {c.type: c.status for c in n.status.conditions}
        out.append(f"{n.metadata.name} | Ready={conds.get('Ready')} | MemoryPressure={conds.get('MemoryPressure')} | DiskPressure={conds.get('DiskPressure')} | PIDPressure={conds.get('PIDPressure')} | CPU={n.status.capacity.get('cpu')} | Mem={n.status.capacity.get('memory')}")
    return "\n".join(out)

# ---------- EVENTS - ALL NAMESPACES ----------

def get_events_all(namespace="all", limit=50):
    """Get recent events in ALL namespaces by default, newest first. ALWAYS call this first for any 'why' question."""
    if namespace == "all":
        ev = v1.list_event_for_all_namespaces()
    else:
        ev = v1.list_namespaced_event(namespace)
    items = sorted(ev.items, key=lambda e: e.last_timestamp or e.metadata.creation_timestamp, reverse=True)[:limit]
    return "\n".join([f"{e.last_timestamp} | {e.metadata.namespace} | {e.type} {e.reason} {e.involved_object.kind}/{e.involved_object.name}: {e.message}" for e in items])

# ---------- WORKLOADS - ALL NAMESPACES ----------

def get_deployments(namespace="all"):
    """Get deployments in ALL namespaces, desired vs ready."""
    if namespace == "all":
        deps = apps_v1.list_deployment_for_all_namespaces()
    else:
        deps = apps_v1.list_namespaced_deployment(namespace)
    return "\n".join([f"{d.metadata.namespace}/{d.metadata.name} | Desired={d.spec.replicas} Ready={d.status.ready_replicas} Available={d.status.available_replicas} | Image={d.spec.template.spec.containers[0].image}" for d in deps.items]) or "No deployments"

def get_daemonsets(namespace="all"):
    """Get DaemonSets in ALL namespaces. Use for Calico, kube-proxy, monitoring agents missing on nodes."""
    if namespace == "all":
        ds = apps_v1.list_daemon_set_for_all_namespaces()
    else:
        ds = apps_v1.list_namespaced_daemon_set(namespace)
    return "\n".join([f"{d.metadata.namespace}/{d.metadata.name} | Desired={d.status.desired_number_scheduled} Ready={d.status.number_ready} | NodeSelector={d.spec.template.spec.node_selector}" for d in ds.items]) or "No DaemonSets"

def get_statefulsets(namespace="all"):
    """Get StatefulSets in ALL namespaces."""
    if namespace == "all":
        sts = apps_v1.list_stateful_set_for_all_namespaces()
    else:
        sts = apps_v1.list_namespaced_stateful_set(namespace)
    return "\n".join([f"{s.metadata.namespace}/{s.metadata.name} | Replicas={s.spec.replicas} Ready={s.status.ready_replicas}" for s in sts.items]) or "No StatefulSets"

def get_jobs_cronjobs(namespace="all"):
    """Get Jobs + CronJobs in ALL namespaces. Use for failed jobs, jobs never scheduled."""
    if namespace == "all":
        jobs = batch_v1.list_job_for_all_namespaces()
        cron = batch_v1.list_cron_job_for_all_namespaces()
    else:
        jobs = batch_v1.list_namespaced_job(namespace)
        cron = batch_v1.list_namespaced_cron_job(namespace)
    out = [f"JOB {j.metadata.namespace}/{j.metadata.name} | Succeeded={j.status.succeeded} Failed={j.status.failed} Active={j.status.active}" for j in jobs.items]
    out += [f"CRONJOB {c.metadata.namespace}/{c.metadata.name} | Schedule={c.spec.schedule} Suspend={c.spec.suspend} LastSchedule={c.status.last_schedule_time}" for c in cron.items]
    return "\n".join(out) or "No Jobs/CronJobs"

# ---------- NETWORKING - ALL NAMESPACES ----------

def get_services(namespace="all"):
    """Get services in ALL namespaces, ClusterIP, ports, selector."""
    if namespace == "all":
        svcs = v1.list_service_for_all_namespaces()
    else:
        svcs = v1.list_namespaced_service(namespace)
    out = []
    for s in svcs.items:
        out.append(f"{s.metadata.namespace}/{s.metadata.name} | Type={s.spec.type} | ClusterIP={s.spec.cluster_ip} | Ports={[(p.port, str(p.target_port), p.node_port) for p in s.spec.ports]} | Selector={s.spec.selector}")
    return "\n".join(out)

def get_endpoints(service_name, namespace="default"):
    """Check if service has endpoints. 0 endpoints = pods not ready or selector mismatch."""
    try:
        ep = v1.read_namespaced_endpoints(service_name, namespace)
        addrs = []
        for subset in ep.subsets or []:
            for a in subset.addresses or []:
                addrs.append(a.ip)
        return f"Service {namespace}/{service_name} endpoints: {addrs if addrs else 'NONE - 0 endpoints! Check selector and pod readiness'}"
    except Exception as e:
        return f"Error: {e}"

def get_ingress(namespace="all"):
    """Get Ingress in ALL namespaces."""
    if namespace == "all":
        ings = networking_v1.list_ingress_for_all_namespaces()
    else:
        ings = networking_v1.list_namespaced_ingress(namespace)
    return "\n".join([f"{i.metadata.namespace}/{i.metadata.name} | Class={i.spec.ingress_class_name} | Hosts={[r.host for r in i.spec.rules or []]}" for i in ings.items]) or "No Ingress"

def get_network_policies(namespace="all"):
    """Get NetworkPolicies in ALL namespaces. Use when pods can't talk to each other."""
    if namespace == "all":
        nps = networking_v1.list_network_policy_for_all_namespaces()
    else:
        nps = networking_v1.list_namespaced_network_policy(namespace)
    return "\n".join([f"{n.metadata.namespace}/{n.metadata.name} | PodSelector={n.spec.pod_selector} | PolicyTypes={n.spec.policy_types}" for n in nps.items]) or "No NetworkPolicies"

# ---------- STORAGE - ALL NAMESPACES ----------

def get_pvc_pv(namespace="all"):
    """Get PVCs + PVs in ALL namespaces. Use for Pending PVC."""
    if namespace == "all":
        pvcs = v1.list_persistent_volume_claim_for_all_namespaces()
    else:
        pvcs = v1.list_namespaced_persistent_volume_claim(namespace)
    pvs = v1.list_persistent_volume()
    out = [f"PVC {p.metadata.namespace}/{p.metadata.name} | {p.status.phase} | StorageClass={p.spec.storage_class_name}" for p in pvcs.items]
    out += [f"PV {p.metadata.name} | {p.status.phase} | Capacity={p.spec.capacity}" for p in pvs.items]
    return "\n".join(out) or "No PVC/PV"

# ---------- CONTROL PLANE ----------

def get_control_plane():
    """Check kube-system control plane: apiserver, etcd, scheduler, coredns, calico."""
    pods = v1.list_namespaced_pod("kube-system")
    return "\n".join([f"{p.metadata.namespace}/{p.metadata.name} | {p.status.phase} | Node={p.spec.node_name} | Restarts={sum(c.restart_count for c in p.status.container_statuses or [])}" for p in pods.items])

def get_namespaces():
    """List all namespaces and their status."""
    ns = v1.list_namespace()
    return "\n".join([f"{n.metadata.name} | {n.status.phase}" for n in ns.items])
