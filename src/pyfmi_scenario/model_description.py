"""Build the scenario FMU's FMI 2.0 ``modelDescription.xml``.

The document comes from ``pyfmi_interfaces``' shared emitter, which maps a
:class:`Reduction` onto the ``pyssp_standard`` FMI 2 object; it is serialized
through ``pyfmi_interfaces``' annotation-aware codec and validated when the
installed ``pyssp_standard`` exposes a validator. No XML is assembled by hand.

The producer-supplied document metadata — ``author``, ``version``,
``numberOfEventIndicators``, and the ordered ``CoSimulation`` capabilities —
travel in the reduction built by :mod:`pyfmi_scenario.model`.
"""

from __future__ import annotations

from pyfmi_interfaces import ModelDescription, ModelDescriptionXmlCodec
from pyfmi_interfaces.model_description.document import (
    model_description_document,
)
from pyssp_standard.standard.fmi2.model import Fmi2ModelDescriptionDocument

from .grammar import Scenario
from .model import DEFAULT_GUID, build_document_reduction

try:
    from pyssp_standard.standard.fmi2.validation import (
        Fmi2ModelDescriptionValidator,
    )
except ImportError:  # pragma: no cover - depends on the installed standard
    Fmi2ModelDescriptionValidator = None


def build_document(
    scenario: Scenario,
    *,
    guid: str = DEFAULT_GUID,
) -> Fmi2ModelDescriptionDocument:
    """The FMI 2.0 document for one scenario, before serialization."""
    return model_description_document(
        build_document_reduction(scenario, guid=guid),
        include_generation_time=False,
    )


def build_model_description(
    scenario: Scenario,
    *,
    guid: str = DEFAULT_GUID,
) -> str:
    """Serialize and validate the XML text for one scenario."""
    document = build_document(scenario, guid=guid)
    xml = ModelDescriptionXmlCodec().serialize(ModelDescription(document))
    if Fmi2ModelDescriptionValidator is not None:
        Fmi2ModelDescriptionValidator().validate(document, xml)
    return xml


__all__ = ["build_document", "build_model_description"]
