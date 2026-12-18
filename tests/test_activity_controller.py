from types import SimpleNamespace

import pytest

from uml_diagrams.diagrams.activity.application.activity_dtos import (
    ActivityTableKind,
    GenerateActivityDiagramRequest,
    SaveActivityTableRequest,
)
from uml_diagrams.diagrams.activity.application.errors import (
    ActivityRenderingError,
    InvalidActivityDraftError,
)
from uml_diagrams.diagrams.activity.domain.entities import Activity, ActivityDiagram
from uml_diagrams.diagrams.activity.interface_adapters.activity_controller import (
    ActivityController,
)


class UseCaseSpy:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = []

    def execute(self, *args):
        self.calls.append(args)
        if self.error is not None:
            raise self.error
        return self.result


def test_controller_delegates_load_save_and_generate_and_returns_results() -> None:
    model = ActivityDiagram(Activity("a", "Activity"))
    load = UseCaseSpy(model)
    save_request = SaveActivityTableRequest(ActivityTableKind.ACTIVITIES, model, model)
    save_result = SimpleNamespace(persisted_model=model)
    save = UseCaseSpy(save_result)
    generate_request = GenerateActivityDiagramRequest(model)
    generation_result = SimpleNamespace(plantuml_source="source", png_bytes=b"png")
    generate = UseCaseSpy(generation_result)
    controller = ActivityController(load, save, generate)

    assert controller.load() is model
    assert controller.save_table(save_request) is save_result
    assert controller.generate(generate_request) is generation_result
    assert load.calls == [()]
    assert save.calls == [(save_request,)]
    assert generate.calls == [(generate_request,)]


@pytest.mark.parametrize("operation", ["save", "generate"])
def test_controller_preserves_application_errors(operation: str) -> None:
    model = ActivityDiagram(Activity("a", "Activity"))
    failure = (
        InvalidActivityDraftError(ValueError("bad draft"))
        if operation == "save"
        else ActivityRenderingError("render failed")
    )
    controller = ActivityController(
        UseCaseSpy(model),
        UseCaseSpy(error=failure),
        UseCaseSpy(error=failure),
    )
    with pytest.raises(type(failure)) as raised:
        if operation == "save":
            controller.save_table(
                SaveActivityTableRequest(ActivityTableKind.ACTIVITIES, model, model)
            )
        else:
            controller.generate(GenerateActivityDiagramRequest(model))
    assert raised.value is failure


def test_controller_holds_only_use_case_dependencies_and_no_model_state() -> None:
    load, save, generate = UseCaseSpy(), UseCaseSpy(), UseCaseSpy()
    controller = ActivityController(load, save, generate)
    assert set(vars(controller)) == {
        "_load_use_case", "_save_use_case", "_generate_use_case"
    }
    assert all(value is not None for value in vars(controller).values())
