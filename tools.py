from kubernetes import client, config
try:
    config.load_incluster_config()
except:
    config.load_kube_config()
v1 = client.CoreV1Api()

def get_pods(namespace="default"):
    """Get all pods and their status in a namespace."""
    pods = v1.list_namespaced_pod(namespace)
    result = []
    for p in pods.items:
        result.append(f"{p.metadata.name} | {p.status.phase}")
    return "\n".join(result) if result else "No pods found"

def get_pod_logs(pod_name, namespace="default"):
    """Get logs of a pod by name."""
    try:
        return v1.read_namespaced_pod_log(pod_name, namespace, tail_lines=100)
    except Exception as e:
        return f"Error getting logs: {e}"

def describe_pod(pod_name, namespace="default"):
    """Get events and details for a pod by name."""
    try:
        pod = v1.read_namespaced_pod(pod_name, namespace)
        events = v1.list_namespaced_event(namespace)
        out = f"Pod: {pod_name}\nPhase: {pod.status.phase}\n\nEvents:\n"
        for e in events.items:
            if pod_name in e.involved_object.name:
                out += f"- {e.reason}: {e.message}\n"
        return out
    except Exception as e:
        return f"Error: {e}"
