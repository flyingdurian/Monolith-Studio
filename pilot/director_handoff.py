"""Explicit Director routing instructions; manual acknowledgements only, no agent dispatch."""
import hashlib,json,copy,re
from engine import NOW
PLAN=json.loads("{\"project\":\"flyingdurian/Monolith-Studio\",\"id\":\"MON-ART-003-handoff-2026-12-04-02\",\"evidence\":\"https://github.com/flyingdurian/Monolith-Studio/issues/4#issuecomment-7431212918\",\"notice\":\"Lead-authored checkpoint, not live specialist status. A prompt must be submitted manually. Record only an action actually taken; no new role or approval is created.\",\"parallel\":[{\"id\":\"ART-B\",\"destination\":\"Existing Pixel Art Director conversation\",\"kind\":\"continuation\",\"prompt\":\"Continue MON-ART-003 under issue #4 and draft PR #6. ART-A organic pose study is received; quality gate not met. Do not repeat the failed gait or expand the rigid rig. For this independent ART-B package, deliver one original approval-desk document/interactive prop set for the existing headquarters: transparent aligned normal and pending-review artwork, proposed native hotspot rectangle/actor or role mapping, layer/depth and placement metadata, editable source, exact hashes and rights/provenance. Preserve existing HQ composition and character identities; do not bake characters or invent workflow events. Coordinate with Lead on #4; actual approval state remains driven by recorded workflow. Use existing free tools only. Keep all motion and creative gates closed. Do not commission or activate another agent, merge, change the game repo, or repeat completed batches. Report delivery or blocker in #4/PR #6, and tell Director to return to Lead on completion.\"},{\"id\":\"CAP-A\",\"destination\":\"New Character Animator / Technical Animation Artist trial conversation\",\"kind\":\"optional_trial_requires_director_authorization\",\"prompt\":\"You are a proposed Character Animator / Technical Animation Artist for Monolith Studio, under the Pixel Art Director for artistic authority and Lead Developer for technical coordination. This is CAP-A, a single zero-extra-cost capability trial, not a production appointment. Read https://github.com/flyingdurian/Monolith-Studio/issues/4 including Director feedback 7430909475 and failed ART-A report 7431212918. Review exact B03/B04 Kapi identity and ART-A study in /Monolith Studio Art Deliveries/. First verify actual accessible free authoring tools, editable source export, and Library/GitHub access; report what you can actually operate. If unable to control integrated full-body poses, stop and report the precise blocker. If capable, produce a small original Kapi side-walk key-pose proof (contact, passing, lift and opposite contact), with integrated shoulders/hips, fur continuity, torso weight transfer and coherent head motion. Preserve B03 identity. Provide editable full-body drawings or continuous deformable rig with corrective shapes, aligned RGBA previews at native/enlarged scale, provenance, hashes, and limitations. Do not reuse/deform neutral art, repeat detached-leg rig, create another unreviewed polished cycle, or expand directions/characters. Save private assets in canonical Library, post findings to issue #4; no art/engineering branch edits, production roster, paid services, trial subscriptions, game edits, navigation or creative acceptance. Art Director reviews identity; Lead reviews capabilities/evidence before any longer assignment. Tell Director to notify Lead when done or blocked.\"}],\"return_timing\":\"immediately_after_dispatch\",\"return_instruction\":\"Both ART-B and CAP-A prompts have been sent (or specify which could not be sent). Continue ENG-B independently now. Do not wait for specialist completion.\",\"on_completion\":\"A specialist has finished or reported a blocker: [which specialist]. Review their latest issue #4 report and continue the appropriate next actions.\",\"decision\":\"No creative approval requested. Sending CAP-A authorizes only the bounded free capability trial, not a production appointment or spending.\"}")

def revision(plan=PLAN):
    return hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(',',':')).encode()).hexdigest()

NEXT_PLAN=json.loads("{\"project\":\"flyingdurian/Monolith-Studio\",\"id\":\"MON-ART-003-handoff-2026-12-04-03\",\"evidence\":\"https://github.com/flyingdurian/Monolith-Studio/issues/4#issuecomment-7431547825\",\"notice\":\"Lead-authored handoff; only the Director can manually submit a prompt. No live agent telemetry.\",\"parallel\":[{\"id\":\"ART-D\",\"owner\":\"Pixel Art Director\",\"destination\":\"Existing Pixel Art Director conversation\",\"kind\":\"continuation\",\"prompt\":\"Continue MON-ART-003, canonical issue #4, draft art PR #6. ART-B is independently received and technically integrated; CAP-A closed blocked, no new animation attempt. ART-D is one independent static environment interaction package: design a small original engineering workstation incoming-delivery/document indicator set, visually consistent with Direction C and B07-r3, with neutral and delivery-awaiting-Lead-review variants. Choose a precise unobstructed existing desktop location in the B02-r2 headquarters, avoiding the approval desk and actor footprints. Preserve the original environment in the neutral variant (pixel-identical composite where an existing object is used). Supply transparent aligned PNG variants, editable source, native rect/depth/hotspot mapped to role lead and actor lead-developer, source hashes, provenance, dimensions and limitations; no scene.json or new runtime schema assumption. State mapping is only a proposal: Lead will bind to actual reconciled evidence; do not invent events or turn delivery into acceptance. Use existing free tools; do not alter prior deliveries, animate, fabricate roles, commission specialists, publish private art, merge or change STICKMAN. Deliver a single source-only incremental archive in /Monolith Studio Art Deliveries/ and exact ledger in PR #6; report in issue #4. Include a fenced monolith-handoff JSON report with version \\\"1.0\\\", plan \\\"MON-ART-003-handoff-2026-12-04-03\\\", action \\\"ART-D\\\", outcome \\\"delivered\\\" or \\\"blocked\\\", artifact {\\\"name\\\": filename, \\\"sha256\\\": exact lowercase checksum, \\\"bytes\\\": integer} and summary. If blocked, artifact may be null with precise reason. The report is a claim until Lead verifies it. Director: notify Lead immediately on result/blocker, no need to wait on other work.\"}],\"return_timing\":\"immediately_after_dispatch\",\"return_instruction\":\"ART-D prompt sent. Continue the next independent Lead engineering task now; do not wait for the Art Director.\",\"on_completion\":\"ART-D has delivered or reported a blocker. Review the exact issue #4 report and continue engineering.\",\"decision\":\"No new appointment or creative approval requested; existing art assignment only.\"}")

def current_plan(p):return p.get('director_active_plan',PLAN)

def handoff_view(engine,project):
    if project!=PLAN['project']:return None
    with engine.lock:
        p=engine.get(project)
        out=copy.deepcopy(current_plan(p));out['revision']=revision(out)
        acknowledged=p.get('director_handoffs',{}).get(out['revision'],{})
        for action in out['parallel']:
            action['manual_record']=acknowledged.get(action['id'])
            action['reconciled_result']=p.get('director_handoff_results',{}).get(out['revision'],{}).get(action['id'])
        out['all_sent']=all(a['manual_record'] is not None for a in out['parallel'])
        out['awaiting_results']=[a['id'] for a in out['parallel'] if a['manual_record'] and not a['reconciled_result']]
        out['history']=[dict(plan=old['id'],action=a['id'],owner=a.get('owner','Pixel Art Director' if a['id']=='ART-B' else 'Character Animator capability trial'),result=p.get('director_handoff_results',{}).get(rev,{}).get(a['id'])) for rev,old in p.get('director_prior_plans',{}).items() for a in old['parallel']]
        return out

def record_sent(engine,project,rev,action_id,evidence=None):
    if project!=PLAN['project']:raise ValueError('Wrong project')
    with engine.lock,engine.db:
        p=engine.get(project);plan=current_plan(p)
        if rev!=revision(plan):raise ValueError('Stale handoff revision; refresh and verify')
        if action_id not in {a['id'] for a in plan['parallel']}:raise ValueError('Unknown handoff action')
        ack=p.setdefault('director_handoffs',{}).setdefault(rev,{})
        if action_id not in ack:
            ack[action_id]={'state':'director-reported-prompt-sent','at':NOW()}
            if evidence:ack[action_id]['evidence']=evidence
            engine.save(p);engine.event(project,'director handoff',action_id+' prompt reported sent; private execution unknown')
    return handoff_view(engine,project)

DISPATCH_EVIDENCE='https://github.com/flyingdurian/Monolith-Studio/issues/4#issuecomment-7431504346'
def apply_reported_dispatch(engine):
    """Curated Director confirmation of these exact two prompts, not live execution."""
    with engine.lock:
        p=engine.get(PLAN['project'])
        for action in ('ART-B','CAP-A'):
            if action not in p.get('director_handoffs',{}).get(revision(),{}):record_sent(engine,PLAN['project'],revision(),action,DISPATCH_EVIDENCE)

CAP_A_RESULT={'status':'trial-closed-blocked','evidence':'https://github.com/flyingdurian/Monolith-Studio/issues/4#issuecomment-7431519598','report_sha256':'23b9d436c2edf6a118e325ab45683e8dfe74c130920f600ef17cbc2169ac9c6b','report_bytes':4144,'detail':'Capability report independently hash-verified; no controlled organic character-authoring capability demonstrated, no character assets or production appointment. No repeat trial without different capability.'}
def apply_capability_result(engine):
    with engine.lock,engine.db:
        p=engine.get(PLAN['project']);results=p.setdefault('director_handoff_results',{}).setdefault(revision(),{})
        if 'CAP-A' not in results:
            results['CAP-A']=copy.deepcopy(CAP_A_RESULT)
            engine.save(p);engine.event(PLAN['project'],'capability trial','CAP-A closed blocked at authoring gate; report independently verified. No production appointment. '+CAP_A_RESULT['evidence'])

ART_B_RESULT={'status':'delivered-technically-integrated','evidence':'https://github.com/flyingdurian/Monolith-Studio/issues/4#issuecomment-7431547825','artifact_name':'mon-art-003-b07-r3.zip','report_sha256':'526cb89d9bb66015b5af31978eeeb3c248e9371dd789fb66c99df9a7af12e2e7','report_bytes':10581303,'detail':'27 declared members independently verified; exact original prop textures integrated in static internal review. No production acceptance.'}

def record_result(engine,project,rev,action,result):
    """Lead-only trusted receipt entry, not exposed as HTTP mutation.
    Caller independently verifies artifact and technical outcome; this function validates
    metadata and dispatch association, not private file bytes or artistic quality."""
    if project!=PLAN['project']:raise ValueError('Wrong project')
    if not isinstance(result,dict) or result.get('status') not in ('delivered-technically-integrated','delivered-verified','trial-closed-blocked','blocked') or not re.fullmatch(r'https://github\.com/flyingdurian/Monolith-Studio/issues/4#issuecomment-[0-9]+',str(result.get('evidence',''))) or not re.fullmatch(r'[0-9a-f]{64}',str(result.get('report_sha256',''))) or type(result.get('report_bytes')) is not int or result['report_bytes']<=0 or not isinstance(result.get('detail'),str) or not result['detail'].strip():raise ValueError('Invalid exact Lead receipt')
    with engine.lock,engine.db:
        p=engine.get(project);active=current_plan(p)
        old=p.get('director_handoff_results',{}).get(rev,{}).get(action)
        if old:
            if old!=result:raise ValueError('Conflicting receipt; preserve immutable result')
            return
        if rev!=revision(active) or action not in {a['id'] for a in active['parallel']} or action not in p.get('director_handoffs',{}).get(rev,{}):raise ValueError('Current dispatched action required')
        p.setdefault('director_handoff_results',{}).setdefault(rev,{})[action]=copy.deepcopy(result)
        engine.save(p);engine.event(project,'specialist receipt',action+' · '+result['status']+' · '+result['evidence'])

def install_plan(engine,plan):
    """Lead-only plan transition; never overwrite an outstanding dispatch."""
    if plan.get('project')!=PLAN['project'] or not isinstance(plan.get('id'),str) or not plan.get('parallel'):raise ValueError('Invalid plan')
    actions=plan['parallel'];ids=[a['id'] for a in actions]
    if len(set(ids))!=len(ids) or any(not all(isinstance(a.get(k),str) and a[k] for k in ('id','destination','prompt','kind')) for a in actions):raise ValueError('Invalid action')
    with engine.lock,engine.db:
        p=engine.get(plan['project']);prev=current_plan(p);rev=revision(prev)
        if revision(plan)==rev:return
        history=p.setdefault('director_prior_plans',{})
        if plan['id']==prev['id'] or any(plan['id']==v['id'] for v in history.values()):raise ValueError('Plan ID already used')
        if any(a['id'] not in p.get('director_handoff_results',{}).get(rev,{}) for a in prev['parallel']):raise ValueError('Prior plan has outstanding results')
        history[rev]=copy.deepcopy(prev);p['director_active_plan']=copy.deepcopy(plan)
        engine.save(p);engine.event(plan['project'],'lead routing','New bounded handoff '+plan['id']+'; no automatic dispatch')

def apply_followup_plan(engine):
    record_result(engine,PLAN['project'],revision(),'ART-B',ART_B_RESULT)
    with engine.lock:
        p=engine.get(PLAN['project'])
        if revision(NEXT_PLAN) not in p.get('director_prior_plans',{}):install_plan(engine,NEXT_PLAN)

ART_D_DISPATCH='https://github.com/flyingdurian/Monolith-Studio/issues/4#issuecomment-7432151807'
def apply_art_d_dispatch(engine):
    """Director confirmed dispatch in chat; canonical Lead record preserves it."""
    with engine.lock:
        p=engine.get(PLAN['project']);rev=revision(NEXT_PLAN)
        if rev not in p.get('director_prior_plans',{}) and revision(current_plan(p))==rev:
            record_sent(engine,PLAN['project'],rev,'ART-D',ART_D_DISPATCH)

ART_D_RESULT={'status':'delivered-technically-integrated','evidence':'https://github.com/flyingdurian/Monolith-Studio/issues/4#issuecomment-7432217713','artifact_name':'mon-art-003-b07-r4.zip','report_sha256':'f7585fcac521d74ecd4963806fe8e755abde7e427f38e160e87b5152912b0fa5','report_bytes':10560500,'detail':'31 members independently verified; original 31-texture dual-prop static runtime validated, both inspection hotspots and verified receipt transitions; no creative acceptance.'}
def apply_art_d_result(engine):
    # Historical verified Lead result, not a claim that private scene files exist on this installation.
    record_result(engine,PLAN['project'],revision(NEXT_PLAN),'ART-D',ART_D_RESULT)

VISUAL_PLAN={'project': 'flyingdurian/Monolith-Studio', 'id': 'MON-ART-003-handoff-2026-12-04-04', 'evidence': 'https://github.com/flyingdurian/Monolith-Studio/issues/4#issuecomment-7432579943', 'notice': 'Lead-authored handoff; manual submission only. No live agent telemetry.', 'parallel': [{'id': 'ART-E', 'owner': 'Pixel Art Director', 'destination': 'Existing Pixel Art Director conversation', 'kind': 'continuation', 'prompt': 'Continue MON-ART-003 as existing Pixel Art Director. Read canonical issue #4 Director feedback comment 7432579943 and the Lead\'s WORLD-SCALE-AMBIENCE.md on the engineering draft PR #7. ART-D is closed. ART-E is one bounded source-only visual proof with two independent parts: (1) independently authored sharper full-body stationary Creative Director and Lead Developer miniatures at approximately 210 visible native pixels tall rather than 150 (reference diagnostic scale 1.4x), preserving exact approved identities, attire and anatomy; no mere resampling as final art. Kapi remains at roughly 95–100 visible pixels, preserve identity. Use original 1672x941 world reference, native foot anchors [650,505], [1410,520], [1110,535] provisional, and exact source ledger; provide editable masters, transparent aligned sprites, anchors, explicit scale and contact-shadow proposals. (2) one clean, isolated window-weather OR monitor loop, not both required; create author-controlled frame artwork within a precise native rectangle, preserve existing light and surroundings, no arbitrary screen-wide rain, no character animation. Provide aligned RGBA atlas, 2–120 equal-size frame cells matching destination rect exactly, frame durations >=50ms, total 0.5–60s, z order, seam-free loop and static first-frame comparison. Purpose window-weather or monitor. Native placement/clip/rights/provenance and exact SHA256 ledger; use only existing zero-extra-cost tools. If either part cannot be made to the quality bar, disclose blocker and deliver only valid part. In the next phase we will plan adaptive physical studio modules for exact roster sizes (Monolith three departmental roles including Pixel Art Director, pilot eight including Director; CAP-A not a permanent seat, Kapi not a department); do not build a fixed twelve-seat room, fabricate tasks, or change the game repo. Do not merge, spend, commission, self-accept, reopen rejected gait or activate navigation. Deliver one immutable source-only B07-r5 or next unused revision, stage interactions, review-only, no active scene.json, via /Monolith Studio Art Deliveries/ and draft PR #6. Include a fenced monolith-handoff JSON with version "1.0", plan "MON-ART-003-handoff-2026-12-04-04", action "ART-E", outcome "delivered" or "blocked", artifact {"name": filename, "sha256": exact lowercase checksum, "bytes": integer} or null if blocked, and summary describing actual completed parts and limitations. A report is a claim until Lead independently verifies it. Notify Director to return to Lead immediately on delivery or blocker.'}], 'return_timing': 'immediately_after_dispatch', 'return_instruction': 'ART-E prompt sent. Continue independent engineering now; do not wait for specialist completion.', 'on_completion': 'ART-E has delivered or reported a blocker. Review exact issue #4 report and continue.', 'decision': 'No new appointment, spending, merge, or creative approval requested.'}

def apply_visual_plan(engine):
    with engine.lock:
        p=engine.get(PLAN['project'])
        if revision(VISUAL_PLAN) not in p.get('director_prior_plans',{}):install_plan(engine,VISUAL_PLAN)

ART_E_DISPATCH='https://github.com/flyingdurian/Monolith-Studio/issues/4#issuecomment-7432995368'
def apply_art_e_dispatch(engine):
    with engine.lock:
        p=engine.get(PLAN['project']);rev=revision(VISUAL_PLAN)
        if rev not in p.get('director_prior_plans',{}) and revision(current_plan(p))==rev:
            record_sent(engine,PLAN['project'],rev,'ART-E',ART_E_DISPATCH)

ART_E_RESULT={'status':'delivered-technically-integrated','evidence':'https://github.com/flyingdurian/Monolith-Studio/issues/4#issuecomment-7433070233','artifact_name':'mon-art-003-b07-r5.zip','report_sha256':'771909155c2f011737f06cf013d681a0c00349e801920a6bfa27a3c906b3a650','report_bytes':21071162,'detail':'Partial ART-E: 34 verified members, original localized rain integrated; direct B03 master-derived static diagnostic independently reproduced and tested. Independent redraw not achieved; no creative acceptance.'}
def apply_art_e_result(engine):
    record_result(engine,PLAN['project'],revision(VISUAL_PLAN),'ART-E',ART_E_RESULT)

LAYOUT_PLAN={'project': 'flyingdurian/Monolith-Studio', 'id': 'MON-ART-003-handoff-2026-12-04-05', 'evidence': 'https://github.com/flyingdurian/Monolith-Studio/issues/4#issuecomment-7433070233', 'notice': 'Lead-authored handoff; manual submission only. No live agent telemetry.', 'parallel': [{'id': 'ART-F', 'owner': 'Pixel Art Director', 'destination': 'Existing Pixel Art Director conversation', 'kind': 'continuation', 'prompt': 'Continue MON-ART-003 under canonical issue #4 and art draft PR #6. ART-E partial receipt closed: localized rain technically integrated; direct B03 native-size static diagnostics are sharper but not independent redraws. Do not retry character animation or redraw tool trials. ART-F is a bounded physical studio layout proof: create an original, coherent compact headquarters with exactly three departmental workstations (Project Director, Lead Developer, Pixel Art Director) plus Kapi as a nondepartmental companion, a shared meeting/lounge area, clear circulation, and Direction C quality. Retain existing world scale (humans ~210 visible native px, Kapi ~100), cohesive perspective, furniture proportions, warmth and windows. Show how an independently reusable one-workstation or small workroom module could connect without visible seams; if current tools cannot deliver reusable art, report precise limits and deliver only a valid static composition/geometry study, not a fake modular claim. Consult docs/STUDIO-MODULES-AND-REVIEW.md on PR #7. Module geometry v1.0 is provisional engineering design; propose better geometry before committing artwork if needed. Preserve source identities, existing props where compatible, and environmental motion as separate layers; give exact native dimensions, floor/obstacle footprints, doorway joins, workstation role/actor mapping, depth/occlusion masks, editable source, provenance and checksums. No fixed 12-seat template or pilot 8-role full studio yet. No paid services, new commission, movement, acceptance, merge or game changes. Deliver one immutable source-only review archive B07-r6 or next unused revision, stage interactions, no active scene.json, via canonical Library and PR #6. Report a fenced monolith-handoff JSON version 1.0, plan MON-ART-003-handoff-2026-12-04-05, action ART-F, outcome delivered or blocked, artifact {name,sha256,bytes} or null if blocked, summary. Notify Director to return to Lead immediately when delivered/blocked.'}, {'id': 'QA-A', 'owner': 'Independent QA / Release Tester trial', 'destination': 'New independent QA / Release Tester conversation', 'kind': 'optional_trial_requires_director_authorization', 'prompt': 'You are proposed Monolith Studio Independent QA / Release Tester, QA-A, one bounded zero-additional-cost capability/quality trial, not a permanent role, no production appointment. Read canonical issue #4 and latest Lead report for ART-E and private internal review bundle. Retrieve exact Monolith-Studio-private-review-ART-E.zip from /Monolith Studio Art Deliveries/ and verify against Lead ledger. First verify actual tool access: Python execution, editable files, actual browser or HTTP testing, Library/GitHub; do not claim unavailable GUI. Independently extract and verify package, test first-launch offline behavior, two-project selection and task/asset isolation, exact roster counts and no phantom seats, station inspection, keyboard/focus and narrow viewport usability, attention marker visibility when actual recorded evidence exists (synthetic fixtures isolated and labeled only), decorative rain and off/reduced-motion, preservation of creative gates. Look for usability and release defects rather than merely rerunning Lead tests. No paid tools, installation requested of Director, private art public upload, repository edits, approval, merges, agent activation, game modifications or movement. If tools insufficient report blocker. Deliver concise reproducible QA report with exact package SHA, environment, steps, expected/actual outcomes, severity, screenshots/logs where available and known limits; save report in private Library and post canonical issue #4 structured report: fenced monolith-handoff JSON version 1.0, plan MON-ART-003-handoff-2026-12-04-05, action QA-A, outcome delivered or blocked, artifact {name,sha256,bytes} (null if blocked), summary. No claim of creative acceptance. Tell Director to notify Lead on result/blocker.'}], 'return_timing': 'immediately_after_dispatch', 'return_instruction': 'ART-F and QA-A prompts sent (or specify which could not be sent). Continue independent engineering now; do not wait for either specialist.', 'on_completion': 'ART-F or QA-A has delivered or reported a blocker. Review exact issue #4 report and continue.', 'decision': 'QA-A is a bounded free trial only; no new production roster seat, spending, creative approval or merge.'}

def apply_layout_plan(engine):
    with engine.lock:
        p=engine.get(PLAN['project'])
        if revision(LAYOUT_PLAN) not in p.get('director_prior_plans',{}):install_plan(engine,LAYOUT_PLAN)

LAYOUT_DISPATCH='https://github.com/flyingdurian/Monolith-Studio/issues/4#issuecomment-7433343019'
def apply_layout_dispatch(engine):
    """Exact Director-reported submissions, not an assertion of private activity."""
    with engine.lock:
        p=engine.get(PLAN['project']);rev=revision(LAYOUT_PLAN)
        if rev not in p.get('director_prior_plans',{}) and revision(current_plan(p))==rev:
            for action in ('ART-F','QA-A'):
                record_sent(engine,PLAN['project'],rev,action,LAYOUT_DISPATCH)

QA_A_RESULT={'status':'trial-closed-blocked','evidence':'https://github.com/flyingdurian/Monolith-Studio/issues/4#issuecomment-7433391797','artifact_name':'Monolith-Studio-QA-A-blocker-report.md','report_sha256':'c5fe581ebedff449954c29504373e6a65475b2f3de5f1c58c1711c123bf81bce','report_bytes':15124,'detail':'Exact private blocker audit independently hash-verified. Package integrity and offline HTTP tests passed; independent duplicate-launch defect reproduced. Managed browser policy blocked interactive QA. Partial useful release evidence, not completed QA or permanent appointment.'}
def apply_qa_a_result(engine):
    record_result(engine,PLAN['project'],revision(LAYOUT_PLAN),'QA-A',QA_A_RESULT)

ART_F_RESULT={'status':'delivered-verified','evidence':'https://github.com/flyingdurian/Monolith-Studio/issues/4#issuecomment-7433549840','artifact_name':'mon-art-003-b07-r6.zip','report_sha256':'6972977fb9607d2e9aa7c4b0cf4ee1434fc1d70b5308adfddd30194ec5855bbf','report_bytes':28428805,'detail':'Partial static layout proof independently verified: 64 members, exact original composition and nine prior ART-E references; 23 nominal static sweeps clear, two fail with +2px envelope. Annex finish and join remain provisional; no active scene or gait clearance. Existing UX-01 scene retained; no creative acceptance.'}
def apply_art_f_result(engine):
    record_result(engine,PLAN['project'],revision(LAYOUT_PLAN),'ART-F',ART_F_RESULT)
