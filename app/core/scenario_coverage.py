"""Small data-only requirement decomposition and explicit case checks, not an NLP judge.

The numeric rule is declared by an operator and witnessed in the approved baseline.
No cart values, UI discovery, provider calls, review decisions or executable expressions.
"""
from collections import Counter
from typing import Annotated, Literal
import re
from pydantic import Field, StrictBool, StrictInt, StrictStr, model_validator

from app.baseline_contracts import BaselineSnapshotV1, Digest, UUIDText, Version
from app.generation_contracts import ProposalRecord, GenerationError
from app.plan_contracts import ScenarioPlanDraftV1, ScenarioPlanV1, scenario_id
from app.core.generation_proposal import proposal_bytes, proposal_digest
from app.core.plan_policy import validate_plan_references

Number = Annotated[StrictInt, Field(ge=-10**9, le=10**9)]
Name = Annotated[StrictStr, Field(pattern=r'^[a-z][a-z0-9_]{0,39}$')]
UI_UNRESOLVED = 'UI/DOM contract unresolved; do not invent interactions.'


class IntegerDesignV1(ProposalRecord):
    schema_version: Version
    project_id: UUIDText
    baseline_digest: Digest
    rule: Literal['bounded_integer_linear_total_and_retain']
    valid_criterion_id: UUIDText
    invalid_criterion_id: UUIDText
    invariant_requirement_id: UUIDText
    input_field: Name
    unit_field: Name
    total_field: Name
    minimum: Number
    maximum: Number
    representative_values: Annotated[tuple[Number, ...], Field(min_length=1, max_length=32)]
    invalid_values: Annotated[tuple[Number, ...], Field(min_length=1, max_length=32)]
    unit_value: Number
    retained_input: Number
    retained_total: Number

    @model_validator(mode='after')
    def coherent(self):
        if (self.minimum > self.maximum or len({self.input_field,self.unit_field,self.total_field}) != 3
                or any(not self.minimum <= v <= self.maximum for v in self.representative_values)
                or any(self.minimum <= v <= self.maximum for v in self.invalid_values)
                or not self.minimum <= self.retained_input <= self.maximum
                or self.retained_total != self.retained_input*self.unit_value
                or len(set(self.representative_values)) != len(self.representative_values)
                or len(set(self.invalid_values)) != len(self.invalid_values)):
            raise GenerationError('COVERAGE_DESIGN_CONFLICT')
        if not {self.minimum-1,self.maximum+1} <= set(self.invalid_values):
            raise GenerationError('COVERAGE_BOUNDARIES_MISSING')
        return self


class DesignCaseV1(ProposalRecord):
    case_id: Annotated[StrictStr, Field(pattern=r'^[a-z0-9][a-z0-9._-]{0,63}$')]
    criterion_id: UUIDText
    input_value: Number
    branch: Literal['valid','invalid']
    is_boundary: StrictBool
    preconditions: tuple[StrictStr, ...]
    action: StrictStr
    assertions: tuple[StrictStr, ...]
    criterion_expected_outcome: StrictStr


class CoverageInventoryV1(ProposalRecord):
    schema_version: Version
    provenance: Literal['operator_authored_requirement_decomposition']
    design: IntegerDesignV1
    source_excerpts: tuple[StrictStr, ...]
    ui_contract_status: Literal['unresolved']
    cases: Annotated[tuple[DesignCaseV1, ...], Field(min_length=1, max_length=66)]


class CoverageBindingV1(ProposalRecord):
    schema_version: Version
    project_id: UUIDText
    baseline_digest: Digest
    inventory_digest: Digest


class CoverageMappingV1(ProposalRecord):
    schema_version: Version
    project_id: UUIDText
    baseline_digest: Digest
    plan_digest: Digest
    # Explicit case -> scenario IDs for older plans; never infer these from titles.
    assignments: Annotated[dict[str, UUIDText], Field(max_length=66)]


def _numbers(text: str) -> set[int]:
    return {int(n) for n in re.findall(r'(?<![\w.])-?\d+(?!\w|\.\d)',text)}


def plan_integer_coverage(value: IntegerDesignV1 | dict, baseline: BaselineSnapshotV1) -> CoverageInventoryV1:
    baseline=BaselineSnapshotV1.model_validate(baseline)
    design = IntegerDesignV1.model_validate(value)
    if (design.project_id,design.baseline_digest) != (baseline.project_id,baseline.digest):
        raise GenerationError('COVERAGE_BASELINE_MISMATCH')
    criteria={c.criterion_id:c for c in baseline.criteria}
    requirements={r.requirement_id:r for r in baseline.requirements}
    try:
        valid=criteria[design.valid_criterion_id];invalid=criteria[design.invalid_criterion_id]
        requirement=requirements[design.invariant_requirement_id]
    except KeyError:
        raise GenerationError('COVERAGE_SOURCE_MISMATCH') from None
    if (valid.requirement_id!=requirement.requirement_id or invalid.requirement_id!=requirement.requirement_id
            or any(c.clarity!='specified' or c.automation_support!='supported' for c in (valid,invalid))):
        raise GenerationError('COVERAGE_SOURCE_MISMATCH')
    # This deliberately narrow profile refuses incomplete/ambiguous numeric witnesses.
    # It does not infer semantic field roles from arbitrary prose; human review remains.
    valid_numbers=_numbers(valid.expected_outcome)
    retained_numbers={design.retained_input,design.retained_total}
    input_phrase=re.escape(design.input_field.replace('_',' '))
    if ({design.minimum,design.maximum} != _numbers(valid.action)
            or not set(design.representative_values) <= _numbers(valid.expected_outcome)
            or set(design.invalid_values) != _numbers(invalid.action)
            or (_numbers(' '.join(valid.preconditions)) & valid_numbers) != {design.unit_value}
            or retained_numbers != _numbers(' '.join(invalid.preconditions))
            or retained_numbers != _numbers(invalid.expected_outcome)
            or not re.search(r'\b'+input_phrase+r'\b',valid.action,re.IGNORECASE)
            or not re.search(r'\b'+input_phrase+r'\b',invalid.action,re.IGNORECASE)):
        raise GenerationError('COVERAGE_FACT_NOT_WITNESSED')
    cases=[]
    values=sorted({design.minimum,design.maximum,*design.representative_values})+list(design.invalid_values)
    for number in values:
        accepted=design.minimum<=number<=design.maximum
        criterion=valid if accepted else invalid
        assertions=([f'Verify {design.input_field} equals {number}.',
                     f'Verify {design.total_field} equals {number*design.unit_value}.'] if accepted else
                    ['Verify a validation message is reported.',
                     f'Verify {design.input_field} remains {design.retained_input}.',
                     f'Verify {design.total_field} remains {design.retained_total}.'])
        assertions.append(f'Verify {design.unit_field} remains {design.unit_value}.')
        cases.append(DesignCaseV1(case_id=f'{design.input_field}-{number}',criterion_id=criterion.criterion_id,
            input_value=number,branch='valid' if accepted else 'invalid',
            is_boundary=number in {design.minimum,design.maximum,design.minimum-1,design.maximum+1},
            preconditions=(*criterion.preconditions,UI_UNRESOLVED),
            action=f'Submit {design.input_field} = {number}.',assertions=tuple(assertions),
            criterion_expected_outcome=criterion.expected_outcome))
    return CoverageInventoryV1(schema_version=1,provenance='operator_authored_requirement_decomposition',
        design=design,source_excerpts=(requirement.description,valid.action,valid.expected_outcome,
            *valid.preconditions,invalid.action,invalid.expected_outcome,*invalid.preconditions),
        ui_contract_status='unresolved',cases=tuple(cases))


def validate_inventory(value: CoverageInventoryV1 | dict, baseline: BaselineSnapshotV1) -> CoverageInventoryV1:
    inventory=CoverageInventoryV1.model_validate(value)
    if proposal_bytes(inventory)!=proposal_bytes(plan_integer_coverage(inventory.design,baseline)):
        raise GenerationError('COVERAGE_INVENTORY_TAMPERED')
    return inventory


def operator_revision(inventory: CoverageInventoryV1 | dict, baseline: BaselineSnapshotV1) -> ScenarioPlanDraftV1:
    inventory=validate_inventory(inventory,baseline)
    mapped={c.criterion_id for c in inventory.cases}
    return ScenarioPlanDraftV1(schema_version=1,project_id=baseline.project_id,baseline_digest=baseline.digest,
        scenarios=tuple(dict(scenario_id=scenario_id(baseline.project_id,c.criterion_id,c.case_id),
            criterion_id=c.criterion_id,scenario_key=c.case_id,
            title=f'{inventory.design.input_field} = {c.input_value} ({c.branch})',
            preconditions=c.preconditions,steps=(c.action,*c.assertions)) for c in inventory.cases),
        dispositions=tuple(dict(criterion_id=c.criterion_id,
            status='unsupported' if c.automation_support=='unsupported' else 'planned' if c.criterion_id in mapped else 'unplanned',
            reason=c.support_reason if c.automation_support=='unsupported' else None if c.criterion_id in mapped else
                'No decision-case decomposition supplied; explicit review required.') for c in baseline.criteria))


def assess_coverage(plan: ScenarioPlanV1, inventory: CoverageInventoryV1 | dict,
                    baseline: BaselineSnapshotV1, mapping: CoverageMappingV1 | dict | None=None) -> dict:
    validate_plan_references(plan,baseline)
    inventory=validate_inventory(inventory,baseline)
    assignments={}
    if mapping is not None:
        mapping=CoverageMappingV1.model_validate(mapping)
        if (mapping.project_id,mapping.baseline_digest,mapping.plan_digest)!=(plan.project_id,plan.baseline_digest,plan.digest):
            raise GenerationError('COVERAGE_MAPPING_MISMATCH')
        assignments=mapping.assignments
        if len(set(assignments.values()))!=len(assignments):
            raise GenerationError('COVERAGE_MAPPING_MISMATCH')
    cases={c.case_id:c for c in inventory.cases};scenarios={s.scenario_id:s for s in plan.scenarios}
    if not assignments.keys()<=cases.keys() or not set(assignments.values())<=scenarios.keys():
        raise GenerationError('COVERAGE_MAPPING_MISMATCH')
    rows=[];used=set();issues=[]
    for case in inventory.cases:
        matches=([scenarios[assignments[case.case_id]]] if case.case_id in assignments else
                 [s for s in plan.scenarios if s.scenario_key==case.case_id])
        scenario=matches[0] if len(matches)==1 else None
        if scenario and scenario.criterion_id!=case.criterion_id:
            raise GenerationError('COVERAGE_MAPPING_MISMATCH')
        complete=False;missing=[];extra=[]
        if scenario:
            if scenario.scenario_id in used:raise GenerationError('COVERAGE_MAPPING_MISMATCH')
            used.add(scenario.scenario_id)
            required=(case.action,*case.assertions)
            missing=[x for x in required if x not in scenario.steps]
            extra=[x for x in scenario.steps if x not in required]
            complete=(not missing and not extra and tuple(scenario.steps)==required
                      and tuple(scenario.preconditions)==case.preconditions)
        if not complete:issues.append('CASE_MISSING' if scenario is None else 'CASE_EXPECTATIONS_UNREVIEWED')
        rows.append(dict(case_id=case.case_id,criterion_id=case.criterion_id,
            scenario_id=scenario.scenario_id if scenario else None,present=scenario is not None,
            complete=complete,boundary=case.is_boundary,branch=case.branch,missing_steps=missing,unreviewed_steps=extra))
    duplicate=sum(n-1 for n in Counter((s.preconditions,s.steps) for s in plan.scenarios).values() if n>1)
    unmapped=set(scenarios)-used
    undecomposed={c.criterion_id for c in baseline.criteria if c.automation_support=='supported'}-{c.criterion_id for c in inventory.cases}
    if duplicate:issues.append('DUPLICATE_SCENARIOS')
    if unmapped:issues.append('UNMAPPED_SCENARIOS')
    if undecomposed:issues.append('CRITERIA_NOT_DECOMPOSED')
    return dict(profile='bounded-integer-decision-cases-v1',provenance=inventory.provenance,
        inventory_digest=proposal_digest(proposal_bytes(inventory)),
        cases=rows,case_presence=dict(covered=sum(r['present'] for r in rows),total=len(rows)),
        fully_specified_behaviors=dict(covered=sum(r['complete'] for r in rows),total=len(rows)),
        boundary_presence=dict(covered=sum(r['present'] and r['boundary'] for r in rows),total=sum(r['boundary'] for r in rows)),
        branch_presence=dict(covered=len({r['branch'] for r in rows if r['present']}),total=len({r['branch'] for r in rows})),
        duplicate_scenarios=duplicate,unmapped_scenario_ids=sorted(unmapped),undecomposed_criterion_ids=sorted(undecomposed),
        approval_eligible=not issues,issues=sorted(set(issues)),ui_contract_status='unresolved',
        semantic_limit='Exact case/action/assertion/precondition checks; paraphrases and arbitrary semantics require human review.',
        approval_authorized=False,execution_authorized=False)
