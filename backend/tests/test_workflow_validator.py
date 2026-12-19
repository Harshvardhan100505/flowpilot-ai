from app.schemas.workflow import WorkflowDefinitionSchema
from app.workflow_engine.validator import validate_workflow_definition


def test_valid_dag_passes():
    defn = WorkflowDefinitionSchema(
        name="Valid Flow",
        nodes=[
            {"id": "n1", "type": "trigger", "label": "Start"},
            {"id": "n2", "type": "data_transformation", "label": "Map"},
            {"id": "n3", "type": "end", "label": "Done"},
        ],
        edges=[
            {"id": "e1", "source": "n1", "target": "n2"},
            {"id": "e2", "source": "n2", "target": "n3"},
        ],
    )
    valid, errors, _warnings, order = validate_workflow_definition(defn)
    assert valid is True
    assert errors == []
    assert order == ["n1", "n2", "n3"]


def test_cycle_rejected():
    defn = WorkflowDefinitionSchema(
        name="Cyclic Flow",
        nodes=[
            {"id": "t", "type": "trigger", "label": "Trigger"},
            {"id": "a", "type": "data_transformation", "label": "A"},
            {"id": "b", "type": "data_transformation", "label": "B"},
        ],
        edges=[
            {"id": "e1", "source": "t", "target": "a"},
            {"id": "e2", "source": "a", "target": "b"},
            {"id": "e3", "source": "b", "target": "a"},
        ],
    )
    valid, errors, _warnings, order = validate_workflow_definition(defn)
    assert valid is False
    assert any("cycle" in e.lower() for e in errors)
    assert order == []


def test_missing_trigger_and_bad_edge_rejected():
    defn = WorkflowDefinitionSchema(
        name="Broken Flow",
        nodes=[{"id": "e", "type": "end", "label": "End"}],
        edges=[{"id": "e1", "source": "e", "target": "ghost"}],
    )
    valid, errors, _warnings, _order = validate_workflow_definition(defn)
    assert valid is False
    assert any("trigger" in e.lower() for e in errors)
    assert any("ghost" in e.lower() for e in errors)


def test_api_node_requires_url():
    defn = WorkflowDefinitionSchema(
        name="Bad API Node",
        nodes=[
            {"id": "t", "type": "trigger", "label": "Start"},
            {"id": "api", "type": "api_request", "label": "Call API", "config": {}},
        ],
        edges=[{"id": "e1", "source": "t", "target": "api"}],
    )
    valid, errors, _warnings, _order = validate_workflow_definition(defn)
    assert valid is False
    assert any("url" in e.lower() for e in errors)
