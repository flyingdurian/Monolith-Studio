"""Explicit Director routing instructions; manual acknowledgements only, no agent dispatch."""
import hashlib,json,copy
from engine import NOW
PLAN=json.loads("{\"project\":\"flyingdurian/Monolith-Studio\",\"id\":\"MON-ART-003-handoff-2026-12-04-02\",\"evidence\":\"https://github.com/flyingdurian/Monolith-Studio/issues/4#issuecomment-7431212918\",\"notice\":\"Lead-authored checkpoint, not live specialist status. A prompt must be submitted manually. Record only an action actually taken; no new role or approval is created.\",\"parallel\":[{\"id\":\"ART-B\",\"destination\":\"Existing Pixel Art Director conversation\",\"kind\":\"continuation\",\"prompt\":\"Continue MON-ART-003 under issue #4 and draft PR #6. ART-A organic pose study is received; quality gate not met. Do not repeat the failed gait or expand the rigid rig. For this independent ART-B package, deliver one original approval-desk document/interactive prop set for the existing headquarters: transparent aligned normal and pending-review artwork, proposed native hotspot rectangle/actor or role mapping, layer/depth and placement metadata, editable source, exact hashes and rights/provenance. Preserve existing HQ composition and character identities; do not bake characters or invent workflow events. Coordinate with Lead on #4; actual approval state remains driven by recorded workflow. Use existing free tools only. Keep all motion and creative gates closed. Do not commission or activate another agent, merge, change the game repo, or repeat completed batches. Report delivery or blocker in #4/PR #6, and tell Director to return to Lead on completion.\"},{\"id\":\"CAP-A\",\"destination\":\"New Character Animator / Technical Animation Artist trial conversation\",\"kind\":\"optional_trial_requires_director_authorization\",\"prompt\":\"You are a proposed Character Animator / Technical Animation Artist for Monolith Studio, under the Pixel Art Director for artistic authority and Lead Developer for technical coordination. This is CAP-A, a single zero-extra-cost capability trial, not a production appointment. Read https://github.com/flyingdurian/Monolith-Studio/issues/4 including Director feedback 7430909475 and failed ART-A report 7431212918. Review exact B03/B04 Kapi identity and ART-A study in /Monolith Studio Art Deliveries/. First verify actual accessible free authoring tools, editable source export, and Library/GitHub access; report what you can actually operate. If unable to control integrated full-body poses, stop and report the precise blocker. If capable, produce a small original Kapi side-walk key-pose proof (contact, passing, lift and opposite contact), with integrated shoulders/hips, fur continuity, torso weight transfer and coherent head motion. Preserve B03 identity. Provide editable full-body drawings or continuous deformable rig with corrective shapes, aligned RGBA previews at native/enlarged scale, provenance, hashes, and limitations. Do not reuse/deform neutral art, repeat detached-leg rig, create another unreviewed polished cycle, or expand directions/characters. Save private assets in canonical Library, post findings to issue #4; no art/engineering branch edits, production roster, paid services, trial subscriptions, game edits, navigation or creative acceptance. Art Director reviews identity; Lead reviews capabilities/evidence before any longer assignment. Tell Director to notify Lead when done or blocked.\"}],\"return_timing\":\"immediately_after_dispatch\",\"return_instruction\":\"Both ART-B and CAP-A prompts have been sent (or specify which could not be sent). Continue ENG-B independently now. Do not wait for specialist completion.\",\"on_completion\":\"A specialist has finished or reported a blocker: [which specialist]. Review their latest issue #4 report and continue the appropriate next actions.\",\"decision\":\"No creative approval requested. Sending CAP-A authorizes only the bounded free capability trial, not a production appointment or spending.\"}")

def revision(plan=PLAN):
    return hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def handoff_view(engine,project):
    if project!=PLAN['project']:return None
    with engine.lock:
        p=engine.get(project)
        out=copy.deepcopy(PLAN);out['revision']=revision()
        acknowledged=p.get('director_handoffs',{}).get(out['revision'],{})
        for action in out['parallel']:
            action['manual_record']=acknowledged.get(action['id'])
            action['reconciled_result']=p.get('director_handoff_results',{}).get(out['revision'],{}).get(action['id'])
        out['all_sent']=all(a['manual_record'] is not None for a in out['parallel'])
        out['awaiting_results']=[a['id'] for a in out['parallel'] if a['manual_record'] and not a['reconciled_result']]
        return out

def record_sent(engine,project,rev,action_id,evidence=None):
    if project!=PLAN['project'] or rev!=revision():raise ValueError('Wrong project or stale handoff revision; refresh and verify')
    if action_id not in {a['id'] for a in PLAN['parallel']}:raise ValueError('Unknown handoff action')
    with engine.lock,engine.db:
        p=engine.get(project)
        ack=p.setdefault('director_handoffs',{}).setdefault(rev,{})
        if action_id not in ack:
            ack[action_id]={'state':'director-reported-prompt-sent','at':NOW()}
            if evidence:ack[action_id]['evidence']=evidence
            engine.save(p);engine.event(project,'director handoff',action_id+' prompt reported sent; private execution unknown')
    return handoff_view(engine,project)

DISPATCH_EVIDENCE='https://github.com/flyingdurian/Monolith-Studio/issues/4#issuecomment-7431504346'
def apply_reported_dispatch(engine):
    """Curated Director confirmation of these exact two prompts, not live execution."""
    for action in ('ART-B','CAP-A'):record_sent(engine,PLAN['project'],revision(),action,DISPATCH_EVIDENCE)

CAP_A_RESULT={'status':'trial-closed-blocked','evidence':'https://github.com/flyingdurian/Monolith-Studio/issues/4#issuecomment-7431519598','report_sha256':'23b9d436c2edf6a118e325ab45683e8dfe74c130920f600ef17cbc2169ac9c6b','report_bytes':4144,'detail':'Capability report independently hash-verified; no controlled organic character-authoring capability demonstrated, no character assets or production appointment. No repeat trial without different capability.'}
def apply_capability_result(engine):
    with engine.lock,engine.db:
        p=engine.get(PLAN['project']);results=p.setdefault('director_handoff_results',{}).setdefault(revision(),{})
        if 'CAP-A' not in results:
            results['CAP-A']=copy.deepcopy(CAP_A_RESULT)
            engine.save(p);engine.event(PLAN['project'],'capability trial','CAP-A closed blocked at authoring gate; report independently verified. No production appointment. '+CAP_A_RESULT['evidence'])
