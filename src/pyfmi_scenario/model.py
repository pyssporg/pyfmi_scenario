"""Map a parsed scenario onto the ``pyfmi_interfaces`` interface model.

Value reference ``0`` is the String parameter ``scenario_input`` and carries the
canonical scenario text as its start value in the FMI document. Outputs are
numbered ``1..N`` in declaration order, and their 1-based XML indices are
``2..N+1`` because the parameter occupies index ``1``.

The same reduction also drives the C header, so it needs storage for every
value reference: the parameter is a declared member and each output is the
``value`` field of a single-Real port payload. The generated C member for an
output is therefore ``<port>.value`` while its FMI name stays the series name.
"""

from __future__ import annotations

from dataclasses import replace

from pyfmi_interfaces import (
    Component,
    Experiment,
    ExportIdentity,
    Reduction,
    Variable,
)
from pyfmi_interfaces.core import Field, PortGroup, resolve

from . import __version__
from .grammar import Scenario, serialize_scenario

MODEL_NAME = "scenario"
MODEL_IDENTIFIER = "scenario"
PARAMETER_NAME = "scenario_input"
DEFAULT_GUID = "9524b75e-dc71-47cd-a02f-e22b95a3f76d"
GENERATION_TOOL = "pyfmi-scenario"
AUTHOR = "pyssporg"
VERSION = __version__
CAPABILITIES = (
    ("canNotUseMemoryManagementFunctions", "true"),
    ("canHandleVariableCommunicationStepSize", "true"),
    ("canInterpolateInputs", "false"),
    ("providesDirectionalDerivative", "false"),
    ("needsExecutionTool", "false"),
    ("canBeInstantiatedOnlyOncePerProcess", "false"),
)
DEFAULT_EXPERIMENT = Experiment(
    start_time=0.0,
    stop_time=10.0,
    tolerance=0.0001,
)


def _build_component(
    scenario: Scenario,
    *,
    parameter_start: str | None,
) -> Component:
    """The resolved component built only through the canonical builders.

    ``with_parameter`` and ``with_port`` derive the variables from the fields
    (including each output's ``<port>.value`` member); ``resolve`` assigns the
    value references and indices in declaration order.
    """
    start = (
        serialize_scenario(scenario)
        if parameter_start is None
        else parameter_start
    )
    component = Component(
        name=MODEL_IDENTIFIER,
        doc=None,
        parameters=(),
        ports=(),
        variables=(),
        attributes=(),
    ).with_parameter(
        Field(PARAMETER_NAME, "String"),
        start=start,
        start_text=start,
        variability="tunable",
    )
    for series in scenario.series:
        component = component.with_port(
            PortGroup(
                name=series.name,
                definition="ScenarioOutput",
                direction="out",
                causality="output",
                fields=(Field("value", "Real"),),
                doc=None,
            )
        )
    reduction = Reduction(
        component=component,
        identity=ExportIdentity(model_name=MODEL_NAME),
        package="",
    )
    return resolve(reduction).component


def build_variables(
    scenario: Scenario,
    *,
    parameter_start: str | None = None,
) -> tuple[Variable, ...]:
    """The parameter and output variables in declaration order."""
    return _build_component(
        scenario, parameter_start=parameter_start
    ).variables


def build_ports(scenario: Scenario) -> tuple[PortGroup, ...]:
    """One output payload per series, giving the C runtime its storage.

    The generated component header declares a struct member per port and maps
    each output value reference to ``&instance-><port>.value``. The port
    definition is shared because every scenario output is a single Real.
    """
    return _build_component(scenario, parameter_start=None).ports


def build_component(scenario: Scenario) -> Component:
    """The single exported component for one scenario.

    The parameter keeps no C++ start value: the canonical scenario text spans
    several lines, and the generated C literal escapes quotes but not
    newlines. The authoritative start value is the one written to
    ``modelDescription.xml`` by :mod:`pyfmi_scenario.model_description`; the
    FMI importer sets the parameter before initialization.
    """
    component = _build_component(scenario, parameter_start=None)
    storage = tuple(
        replace(variable, start=None, start_text=None)
        if variable.causality == "parameter"
        else variable
        for variable in component.variables
    )
    return replace(
        component,
        variables=storage,
        capabilities=CAPABILITIES,
        initial_unknowns=(),
    )


def build_reduction(
    scenario: Scenario,
    *,
    guid: str = DEFAULT_GUID,
) -> Reduction:
    """The complete generator input for one scenario."""
    return Reduction(
        component=build_component(scenario),
        identity=ExportIdentity(
            model_name=MODEL_NAME,
            guid=guid,
        ),
        package="",
        experiment=DEFAULT_EXPERIMENT,
        generation_tool=GENERATION_TOOL,
        author=AUTHOR,
        version=VERSION,
        number_of_event_indicators=0,
    )


def build_document_reduction(
    scenario: Scenario,
    *,
    guid: str = DEFAULT_GUID,
) -> Reduction:
    """The reduction for the FMI document, retaining the parameter start text.

    The XML writer emits a variable's ``start_text``;
    :func:`build_component` strips it for the C code generator. The document
    reduction keeps the codegen metadata but swaps the canonical
    :func:`build_variables` back in, so the parameter start reaches the XML.
    """
    return Reduction(
        component=replace(
            build_component(scenario),
            variables=build_variables(scenario),
        ),
        identity=ExportIdentity(
            model_name=MODEL_NAME,
            guid=guid,
        ),
        package="",
        experiment=DEFAULT_EXPERIMENT,
        generation_tool=GENERATION_TOOL,
        author=AUTHOR,
        version=VERSION,
        number_of_event_indicators=0,
    )


__all__ = [
    "AUTHOR",
    "DEFAULT_EXPERIMENT",
    "DEFAULT_GUID",
    "GENERATION_TOOL",
    "MODEL_IDENTIFIER",
    "MODEL_NAME",
    "PARAMETER_NAME",
    "VERSION",
    "build_component",
    "build_document_reduction",
    "build_ports",
    "build_reduction",
    "build_variables",
]
