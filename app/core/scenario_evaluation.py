"""Independent design-evidence triage; never execution proof or approval authority."""
from typing import Annotated
from pydantic import Field
from app.baseline_contracts import Digest,UUIDText,Version
from app.generation_contracts import ProposalRecord,Content,ScenarioProposalV1,GenerationError
from app.core.scenario_grounding import ScenarioGroundingV1
from app.plan_contracts import scenario_id


class BehaviorExpectationV1(ProposalRecord):
    behavior_id: Content
    criterion_id: UUIDText
    description: Content
    # Each group requires at least one literal alternative. This is conservative
    # textual evidence, not arbitrary natural-language implication or regex code.
    all_groups: Annotated[tuple[tuple[Content,...],...],Field(min_length=1,max_length=16)]


class ScenarioEvaluationRulesV1(ProposalRecord):
    schema_version: Version
    baseline_digest: Digest
    provenance: Content
    behaviors: Annotated[tuple[BehaviorExpectationV1,...],Field(min_length=1,max_length=500)]
    unsupported_literals: Annotated[tuple[Content,...],Field(max_length=32)]


def assess_design(proposal,baseline,grounding,rules):
    proposal=ScenarioProposalV1.model_validate(proposal)
    grounding=ScenarioGroundingV1.model_validate(grounding)
    rules=ScenarioEvaluationRulesV1.model_validate(rules)
    criteria={c.criterion_id:c for c in baseline.criteria}
    selected=set(grounding.selected_criterion_ids);unselected=set(grounding.unselected_criterion_ids)
    if (rules.baseline_digest!=baseline.digest or grounding.baseline_digest!=baseline.digest
            or grounding.project_id!=baseline.project_id or selected&unselected or selected|unselected!=criteria.keys()
            or any(b.criterion_id not in selected or any(not g for g in b.all_groups) for b in rules.behaviors)
            or len({b.behavior_id for b in rules.behaviors})!=len(rules.behaviors)):
        raise GenerationError('SCENARIO_EVALUATION_SUBJECT_MISMATCH')
    rows=[];seen={};duplicates=[];assumptions=[];oracles=[]
    for s in proposal.scenarios:
        sid=scenario_id(baseline.project_id,s.criterion_id,s.scenario_key)
        text='\n'.join((*s.preconditions,*s.steps)).casefold()
        row=dict(scenario_id=sid,criterion_id=s.criterion_id,text=text)
        rows.append(row)
        signature=(s.criterion_id,' '.join(text.split()))
        if signature in seen:duplicates.append([seen[signature],sid])
        else:seen[signature]=sid
        if s.criterion_id not in criteria or s.criterion_expected_outcome!=criteria[s.criterion_id].expected_outcome:oracles.append(sid)
        signals=[v for v in rules.unsupported_literals if v.casefold() in text]
        if signals:assumptions.append(dict(scenario_id=sid,signals=signals))
    behaviors=[]
    for b in rules.behaviors:
        candidates=[r for r in rows if r['criterion_id']==b.criterion_id]
        evidence=[r['scenario_id'] for r in candidates if all(any(v.casefold() in r['text'] for v in group) for group in b.all_groups)]
        behaviors.append(dict(behavior_id=b.behavior_id,criterion_id=b.criterion_id,description=b.description,
            text_evidence_scenario_ids=evidence,status='text_evidence_present' if evidence else 'missing_or_not_explicit'))
    mapped={r['criterion_id'] for r in rows}
    return dict(baseline_digest=baseline.digest,selected_criterion_count=len(selected),
        selected_criteria_with_scenarios=len(selected&mapped),missing_selected_criterion_ids=sorted(selected-mapped),
        explicitly_unselected_criterion_ids=sorted(unselected),unselected_criteria_with_scenarios=sorted(unselected&mapped),
        behaviors=behaviors,behavior_text_evidence_count=sum(bool(b['text_evidence_scenario_ids']) for b in behaviors),
        behavior_count=len(behaviors),oracle_mismatch_scenario_ids=oracles,
        unsupported_assumption_signals=assumptions,exact_duplicate_scenario_pairs=duplicates,
        overlapping_criterion_ids=sorted(k for k in selected if sum(r['criterion_id']==k for r in rows)>1),
        unknown_criterion_ids=sorted(mapped-criteria.keys()),
        limitation='Literal evidence triage only. Actor causality, ordering, contradictions and unsupported actions require independent semantic review.',
        criterion_pass_claimed=False,execution_performed=False,approval_issued=False)
