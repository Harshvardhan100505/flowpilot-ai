from collections import deque
from typing import Dict, List, Set, Tuple

from app.schemas.workflow import NodeType, WorkflowDefinitionSchema


def validate_workflow_definition(definition: WorkflowDefinitionSchema) -> Tuple[bool, List[str], List[str], List[str]]:
    """
    Validate a workflow DAG against structural, reference, cycle, and node config rules.
    Returns (valid, errors, warnings, topological_order).
    """
    errors: List[str] = []
    warnings: List[str] = []

    if not definition.nodes:
        return False, ["Workflow must contain at least one node."], warnings, []

    node_map: Dict[str, object] = {}
    trigger_nodes: List[str] = []
    end_nodes: List[str] = []

    for node in definition.nodes:
        if node.id in node_map:
            errors.append(f"Duplicate node ID detected: '{node.id}'.")
        node_map[node.id] = node
        if node.type == NodeType.TRIGGER:
            trigger_nodes.append(node.id)
        elif node.type == NodeType.END:
            end_nodes.append(node.id)

        # Basic node-specific configuration checks
        if node.type == NodeType.API_REQUEST:
            url = str(node.config.get("url") or "").strip()
            if not url:
                errors.append(f"API Request node '{node.label}' ({node.id}) requires a 'url' in config.")
            elif not (url.startswith("http://") or url.startswith("https://") or "{{" in url):
                errors.append(f"API Request node '{node.label}' ({node.id}) URL must start with http:// or https://.")

        if node.type == NodeType.CONDITIONAL_BRANCH:
            field = str(node.config.get("field") or "").strip()
            if not field:
                errors.append(
                    f"Conditional Branch node '{node.label}' ({node.id}) requires a 'field' expression in config."
                )

    if len(trigger_nodes) == 0:
        errors.append("Workflow must include at least one Trigger node.")
    elif len(trigger_nodes) > 1:
        warnings.append("Workflow contains multiple Trigger nodes; all will be treated as entry points.")

    if len(end_nodes) == 0:
        warnings.append("Workflow has no End node; execution completes after terminal nodes.")

    # Edge integrity checks
    adj: Dict[str, List[str]] = {nid: [] for nid in node_map}
    in_degree: Dict[str, int] = {nid: 0 for nid in node_map}
    edge_ids: Set[str] = set()

    for edge in definition.edges:
        if edge.id in edge_ids:
            errors.append(f"Duplicate edge ID detected: '{edge.id}'.")
        edge_ids.add(edge.id)

        if edge.source not in node_map:
            errors.append(f"Edge '{edge.id}' references missing source node '{edge.source}'.")
            continue
        if edge.target not in node_map:
            errors.append(f"Edge '{edge.id}' references missing target node '{edge.target}'.")
            continue
        if edge.source == edge.target:
            errors.append(f"Self-loop edge detected on node '{edge.source}'.")
            continue
        adj[edge.source].append(edge.target)
        in_degree[edge.target] += 1

    # Cycle detection via Kahn's topological sort
    queue = deque([nid for nid, deg in in_degree.items() if deg == 0])
    order: List[str] = []
    while queue:
        current = queue.popleft()
        order.append(current)
        for nxt in adj.get(current, []):
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                queue.append(nxt)

    if len(order) != len(node_map):
        errors.append("Workflow contains a cycle. Workflows must be Directed Acyclic Graphs (DAGs).")

    # Warn about isolated non-trigger nodes
    if len(node_map) > 1:
        connected: Set[str] = set()
        for edge in definition.edges:
            connected.add(edge.source)
            connected.add(edge.target)
        for nid in node_map:
            if nid not in connected:
                warnings.append(f"Node '{nid}' is not connected to any edges.")

    valid = len(errors) == 0
    return valid, errors, warnings, order if valid else []
