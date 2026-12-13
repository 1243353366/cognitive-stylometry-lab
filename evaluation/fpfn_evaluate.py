import json, sys, itertools
from collections import Counter, defaultdict
sys.path.insert(0, ".")
sys.path.insert(0, "evaluation")
from fpfn_datasets import SEGMENTS, EXISTING_RELABEL, COUNTS, LINES, GENRE_DOCS
from corpus.scripts.annotate import annotate_segment
from corpus.scripts.document_genre import classify_genre, directive_verb, is_heading, GENRE_FAMILIES, GENRE_TYPES
from screenshot.ingest import parse_record
from screenshot.explain import explain, _stylometry_layer, _both_sides
from bridge.profile import Observation, StackedProfile

R = {}
def prf(tp, fp, fn, tn=None):
    p = tp/(tp+fp) if tp+fp else None
    r = tp/(tp+fn) if tp+fn else None
    f = 2*p*r/(p+r) if p and r else (0.0 if (p is not None and r is not None) else None)
    d = {"TP":tp,"FP":fp,"FN":fn,"precision":round(p,3) if p is not None else None,
         "recall":round(r,3) if r is not None else None,"F1":round(f,3) if f is not None else None}
    if tn is not None:
        d["TN"]=tn; d["accuracy"]=round((tp+tn)/(tp+fp+fn+tn),3) if tp+fp+fn+tn else None
        d["specificity"]=round(tn/(tn+fp),3) if tn+fp else None
    return d
def multiclass(pairs, labels):
    conf = Counter(pairs); out={}
    for lab in labels:
        tp=conf[(lab,lab)]; fp=sum(v for (t,p),v in conf.items() if p==lab and t!=lab)
        fn=sum(v for (t,p),v in conf.items() if t==lab and p!=lab)
        tn=len(pairs)-tp-fp-fn
        out[lab]=prf(tp,fp,fn,tn); out[lab]["support"]=tp+fn
    acc=sum(conf[(l,l)] for l in labels)/len(pairs)
    macro_f1=sum(out[l]["F1"] or 0 for l in labels)/len(labels)
    return {"n":len(pairs),"accuracy":round(acc,3),"macro_F1":round(macro_f1,3),
            "per_class":out,
            "confusion":{f"{t}->{p}":v for (t,p),v in sorted(conf.items()) if t!=p}}
def multilabel(rows, labels):
    # rows: (truth_set, pred_set, text)
    out={}; exact=sum(1 for t,p,_ in rows if t==p)
    for lab in labels:
        tp=sum(1 for t,p,_ in rows if lab in t and lab in p)
        fp=sum(1 for t,p,_ in rows if lab not in t and lab in p)
        fn=sum(1 for t,p,_ in rows if lab in t and lab not in p)
        tn=len(rows)-tp-fp-fn
        out[lab]=prf(tp,fp,fn,tn)
    micro_tp=sum(out[l]["TP"] for l in labels); micro_fp=sum(out[l]["FP"] for l in labels); micro_fn=sum(out[l]["FN"] for l in labels)
    return {"n_segments":len(rows),"exact_set_match":f"{exact}/{len(rows)}",
            "per_label":out,"micro":prf(micro_tp,micro_fp,micro_fn)}
def vals(ann, cat): return {a["value"] for a in ann if a["category"]==cat}
def counts_of(ann, cat, prefixmap):
    c=Counter()
    for a in ann:
        if a["category"]==cat and ":" in a["value"]:
            c[prefixmap[a["value"].split(":",1)[0]]]+=1
    return c

# ---------- existing genre ----------
genre_data=json.load(open("calibration/genre-dataset.json"))
pairs=[]; gate_pairs=[]; conf_acc=defaultdict(lambda:[0,0]); mixed_n=0; examples=[]
for s in genre_data["samples"]:
    res=classify_genre(s["text"]); pred=res["primary"]; truth=s["genre"]
    pairs.append((truth,pred))
    gate_pairs.append((GENRE_FAMILIES[truth]=="directive", res["gates"]["source_provenance"]=="suppressed"))
    conf_acc[res["confidence"]][1]+=1; conf_acc[res["confidence"]][0]+= pred==truth
    mixed_n+=res["mixed"]
    if pred!=truth: examples.append({"id":s["id"],"truth":truth,"pred":pred,"confidence":res["confidence"],"margin":res["margin"],"mixed":res["mixed"],"text":s["text"]})
R["existing_genre"]=multiclass(pairs, list(GENRE_TYPES))
R["existing_genre"]["family"]=multiclass([(GENRE_FAMILIES[t],GENRE_FAMILIES[p]) for t,p in pairs],
                                        ["account","directive","exposition","reflection"])
tp=sum(1 for t,p in gate_pairs if t and p); fp=sum(1 for t,p in gate_pairs if not t and p)
fn=sum(1 for t,p in gate_pairs if t and not p); tn=sum(1 for t,p in gate_pairs if not t and not p)
R["existing_genre"]["directive_gate_suppression"]=prf(tp,fp,fn,tn)
R["existing_genre"]["confidence_strata"]={k:f"{v[0]}/{v[1]}" for k,v in sorted(conf_acc.items())}
R["existing_genre"]["mixed_flagged"]=mixed_n
R["existing_genre"]["errors"]=examples
# length alone: repeat each sample to >=200 words; and join all 8 same-genre
rep_pairs=[]; join_pairs=[]
for s in genre_data["samples"]:
    txt=s["text"]
    while len(txt.split())<200: txt+=" "+s["text"]
    rep_pairs.append((s["genre"], classify_genre(txt)["primary"]))
for g in GENRE_TYPES:
    txt="\n\n".join(s["text"] for s in genre_data["samples"] if s["genre"]==g)
    join_pairs.append((g, classify_genre(txt)["primary"], len(txt.split())))
R["existing_genre"]["repeated_to_200w_accuracy"]=round(sum(t==p for t,p in rep_pairs)/len(rep_pairs),3)
R["existing_genre"]["joined_8_same_genre"]=join_pairs

# ---------- existing source/agency/modality ----------
cal=json.load(open("calibration/dataset.json"))
segs=[s for s in cal["samples"] if s["id"].startswith("seg-")]
src_pairs=[]; agency_rows=[]; modality_rows=[]
for s in segs:
    ann=annotate_segment(s["text"])
    src_pairs.append((s["labels"]["source"], next(iter(vals(ann,"source_attribution")),"unknown")))
    t_ag,t_mo=EXISTING_RELABEL[s["id"]]
    agency_rows.append((t_ag, vals(ann,"agency")-{"unspecified"}, s["text"]))
    modality_rows.append((t_mo, vals(ann,"modality"), s["text"]))
R["existing_source"]=multiclass(src_pairs, ["firsthand claimed","hearsay claimed","inference","unknown"])
claimed=[(t!="unknown",p!="unknown") for t,p in src_pairs]
R["existing_source"]["claimed_vs_unknown"]=prf(
    sum(1 for t,p in claimed if t and p),sum(1 for t,p in claimed if not t and p),
    sum(1 for t,p in claimed if t and not p),sum(1 for t,p in claimed if not t and not p))
R["existing_agency_exhaustive_relabel"]=multilabel(agency_rows,["actor","recipient","experiencer"])
R["existing_modality_exhaustive_relabel"]=multilabel(modality_rows,["certain","possible","intended","hypothetical"])
R["existing_agency_errors"]=[{"text":x,"truth":sorted(t),"pred":sorted(p)} for t,p,x in agency_rows if t!=p]
R["existing_modality_errors"]=[{"text":x,"truth":sorted(t),"pred":sorted(p)} for t,p,x in modality_rows if t!=p]

# ---------- synthetic source/agency/modality ----------
SRC={"F":"firsthand claimed","H":"hearsay claimed","I":"inference","U":"unknown"}
sp=[]; ar=[]; mr=[]; serr=[]
for text,src,ag,mo in SEGMENTS:
    ann=annotate_segment(text)
    pred=next(iter(vals(ann,"source_attribution")),"unknown")
    sp.append((SRC[src],pred))
    if SRC[src]!=pred: serr.append({"text":text,"truth":SRC[src],"pred":pred})
    ar.append((ag, vals(ann,"agency")-{"unspecified"}, text))
    mr.append((mo, vals(ann,"modality"), text))
R["synthetic_source"]=multiclass(sp, list(SRC.values()))
claimed=[(t!="unknown",p!="unknown") for t,p in sp]
R["synthetic_source"]["claimed_vs_unknown"]=prf(
    sum(1 for t,p in claimed if t and p),sum(1 for t,p in claimed if not t and p),
    sum(1 for t,p in claimed if t and not p),sum(1 for t,p in claimed if not t and not p))
R["synthetic_source"]["errors"]=serr
R["synthetic_agency"]=multilabel(ar,["actor","recipient","experiencer"])
R["synthetic_agency_errors"]=[{"text":x,"truth":sorted(t),"pred":sorted(p)} for t,p,x in ar if t!=p]
R["synthetic_modality"]=multilabel(mr,["certain","possible","intended","hypothetical"])
R["synthetic_modality_errors"]=[{"text":x,"truth":sorted(t),"pred":sorted(p)} for t,p,x in mr if t!=p]

# ---------- pronoun / verb counts ----------
PMAP={"first_person_singular":"fps","first_person_plural":"fpp","second_person":"sp","third_person":"tp","impersonal":"imp"}
VMAP={"physical_action":"phys","communication":"comm","mental_state":"mental","causation":"caus","movement":"move","intentionality":"intent","perception":"perc","epistemic":"epist"}
AMAP={"descriptive_action":"desc","interpretive_action":"interp","state":"state"}
def count_eval(get_pred, keyidx, labels):
    per={l:[0,0,0] for l in labels}; exact=0; mae=0; errs=[]
    for row in COUNTS:
        truth=row[keyidx]; pred=get_pred(row[0])
        if all(pred.get(l,0)==truth.get(l,0) for l in labels): exact+=1
        else: errs.append({"text":row[0],"truth":truth,"pred":dict(pred)})
        for l in labels:
            t,p=truth.get(l,0),pred.get(l,0)
            per[l][0]+=min(t,p); per[l][1]+=max(p-t,0); per[l][2]+=max(t-p,0)
            mae+=abs(p-t)
    return {"n_segments":len(COUNTS),"exact_segment_match":f"{exact}/{len(COUNTS)}",
            "mean_abs_count_error_per_segment_all_classes":round(mae/len(COUNTS),3),
            "per_class":{l:prf(*per[l]) for l in labels},
            "micro":prf(sum(v[0] for v in per.values()),sum(v[1] for v in per.values()),sum(v[2] for v in per.values())),
            "errors":errs}
R["synthetic_pronoun_counts"]=count_eval(lambda t:counts_of(annotate_segment(t),"pronoun_reference",PMAP),1,list(PMAP.values()))
R["synthetic_verb_semantics_counts"]=count_eval(lambda t:counts_of(annotate_segment(t),"verb_semantics",VMAP),2,list(VMAP.values()))
R["synthetic_verb_abstraction_counts"]=count_eval(lambda t:counts_of(annotate_segment(t),"verb_abstraction",AMAP),3,list(AMAP.values()))
tense_rows=[(row[4], vals(annotate_segment(row[0]),"tense_aspect")-{"unspecified"}, row[0]) for row in COUNTS]
R["synthetic_tense"]=multilabel(tense_rows,["past","future","ongoing"])
R["synthetic_tense_errors"]=[{"text":x,"truth":sorted(t),"pred":sorted(p)} for t,p,x in tense_rows if t!=p]
# POS: predicted VERB tokens vs hand verb-token count (occurrence TP=min)
tp=fp=fn=0; pos_errs=[]
for row in COUNTS:
    pred=sum(1 for a in annotate_segment(row[0]) if a["category"]=="part_of_speech")
    t=row[5]; tp+=min(t,pred); fp+=max(pred-t,0); fn+=max(t-pred,0)
    if pred!=t: pos_errs.append({"text":row[0],"truth_verb_tokens":t,"pred":pred})
R["synthetic_pos_verb_tokens"]=prf(tp,fp,fn); R["synthetic_pos_errors"]=pos_errs
# derived stylometry aggregate over COUNTS as one prose doc
prose=[{"text":r[0],"annotations":annotate_segment(r[0])} for r in COUNTS]
layer=_stylometry_layer(prose, directive_family=False)["observed"]
hand_pron=Counter(); hand_verb=Counter(); hand_abs=Counter()
for r in COUNTS:
    hand_pron.update(r[1]); hand_verb.update(r[2]); hand_abs.update(r[3])
R["stylometry_aggregate"]={"observed":layer,
  "hand_pronouns":{k:hand_pron.get(v,0) for k,v in PMAP.items()},
  "hand_verbs":{k:hand_verb.get(v,0) for k,v in VMAP.items()},
  "hand_abstraction":{k:hand_abs.get(v,0) for k,v in AMAP.items()}}
# hand third-person-action / experiencer segment truth from COUNTS+SEGMENTS defs:
# displaced truth: tp pronoun present, action verb (desc/interp) present, no first person
disp_t=disp_p=0
for r in COUNTS:
    if r[1].get("tp") and (r[3].get("desc") or r[3].get("interp")) and not (r[1].get("fps") or r[1].get("fpp")): disp_t+=1
R["stylometry_aggregate"]["hand_third_person_action_segments"]=disp_t

# ---------- directive / heading ----------
def binary(rows):
    tp=sum(1 for t,p in rows if t and p); fp=sum(1 for t,p in rows if not t and p)
    fn=sum(1 for t,p in rows if t and not p); tn=sum(1 for t,p in rows if not t and not p)
    return prf(tp,fp,fn,tn)
R["directive_imperative_mood"]=binary([(bool(i), bool(directive_verb(t))) for t,i,d,h in LINES])
R["directive_function"]=binary([(bool(d), bool(directive_verb(t))) for t,i,d,h in LINES])
R["heading"]=binary([(bool(h), is_heading(t)) for t,i,d,h in LINES])
R["directive_errors"]=[{"text":t,"imperative":i,"function":d,"pred_verb":directive_verb(t)}
                       for t,i,d,h in LINES if bool(d)!=bool(directive_verb(t))]
R["heading_errors"]=[{"text":t,"truth":h,"pred":is_heading(t)} for t,i,d,h in LINES if bool(h)!=is_heading(t)]

# ---------- synthetic genre + gating end-to-end ----------
gp=[]; gate=[]; gerr=[]; stylo=[]
for gid,truth,text in GENRE_DOCS:
    res=classify_genre(text); pred=res["primary"]
    suppressed=res["gates"]["source_provenance"]=="suppressed"
    if truth in GENRE_FAMILIES:
        gp.append((truth,pred))
        gate_truth = GENRE_FAMILIES[truth]=="directive"
    elif truth=="mixed-directive":
        gate_truth=True
    else:
        gate_truth=False
    gate.append((gate_truth,suppressed))
    # end-to-end explain (min waived: docs <200w by design, genre layer has no min)
    ex=explain(parse_record({"screenshot_id":gid,"transcription":text},enforce_minimum=False),enforce_minimum=False)
    stylo_status=ex["writing_profile"]["stylometry_layer"]["status"]
    stylo.append((gate_truth, stylo_status=="not_assessed"))
    if (truth in GENRE_FAMILIES and pred!=truth) or gate_truth!=suppressed or res["mixed"]!=(truth.startswith("mixed")):
        gerr.append({"id":gid,"truth":truth,"pred":pred,"family":GENRE_FAMILIES.get(pred),
                     "confidence":res["confidence"],"margin":res["margin"],"mixed":res["mixed"],
                     "blocks":res["blocks"],"gates":res["gates"],"stylometry":stylo_status,
                     "scores":res["scores"][:3]})
R["synthetic_genre_single"]=multiclass(gp,list(GENRE_TYPES))
R["synthetic_genre_single"]["family"]=multiclass([(GENRE_FAMILIES[t],GENRE_FAMILIES[p]) for t,p in gp],
                                                ["account","directive","exposition","reflection"])
R["synthetic_gate_suppression_all32"]=binary(gate)
R["synthetic_stylometry_not_assessed_vs_directive_truth"]=binary(stylo)
R["synthetic_genre_errors"]=gerr
R["synthetic_mixed_flag"]={"truth_mixed_flagged":sum(1 for gid,t,x in GENRE_DOCS if t.startswith("mixed") and classify_genre(x)["mixed"]),
                           "truth_mixed_total":sum(1 for gid,t,x in GENRE_DOCS if t.startswith("mixed")),
                           "single_flagged_mixed":sum(1 for gid,t,x in GENRE_DOCS if t in GENRE_FAMILIES and classify_genre(x)["mixed"])}

# ---------- both-sides / writing-profile probes ----------
PROBES={
 "named_actor_account": ("Maria grabbed the keys. Maria handed the envelope to Daniel. "
   "Daniel opened the envelope slowly. The committee reviewed the documents carefully. "
   "Sarah closed the door behind them."),
 "complete_short_sentences": "I saw him leave yesterday. She closed the gate quietly. We walked home together slowly. He read the letter twice.",
 "normal_repetition": "The committee said the committee would publish the report after the committee met again next week.",
 "directive_doc": "\n".join(["- Revoke credentials after exposure.","- Rotate keys every ninety days.",
   "- Preserve logs for one year.","- Notify the duty manager.","- Never share passwords."]*4),
 "substring_modality": "Life is different here. A mighty river flooded the town. The unplanned outage lasted an hour.",
}
probe_out={}
for name,text in PROBES.items():
    ex=explain(parse_record({"screenshot_id":name,"transcription":text},enforce_minimum=False),enforce_minimum=False)
    probe_out[name]={"genre":ex["document_genre"]["primary"],"gates":ex["document_genre"]["gates"],
      "both_sides":{p["pattern"]:p["observed_segments"] for p in ex["both_sides"]["patterns"]},
      "profile_strengths":ex["writing_profile"]["strengths"],
      "profile_weaknesses":ex["writing_profile"]["weaknesses"],
      "stylometry_status":ex["writing_profile"]["stylometry_layer"]["status"]}
R["probes"]=probe_out
# stored-genre trust probe: account text + hand-supplied directive genre
ing=parse_record({"screenshot_id":"x","transcription":PROBES["complete_short_sentences"]},enforce_minimum=False)
ing["document_genre"]={"primary":"policy","gates":{"source_provenance":"suppressed","agency_omission":"suppressed","imperative_action":"applied"}}
ex=explain(ing,enforce_minimum=False)
R["probes"]["stored_genre_override"]={"gates_applied_source":ex["information_source"][0],
  "stylometry":ex["writing_profile"]["stylometry_layer"]["status"],
  "not_assessed":ex["writing_profile"]["not_assessed"]}

# ---------- bridge/profile logic conformance ----------
def obs(layer,dim="anger",conf="possible",stance="supports",freq=1,**kw):
    return Observation(layer=layer,dimension=dim,evidence="quoted evidence",confidence=conf,stance=stance,frequency=freq,**kw)
cases=[]
def case(name, observations, expected):
    p=StackedProfile(); [p.add(o) for o in observations]
    got=p.dimension_summary("anger")["confidence"]
    cases.append({"case":name,"expected":expected,"got":got,"pass":got==expected})
case("two layers possible",[obs("ealf"),obs("conflict")],"possible")
case("two layers low",[obs("ealf",conf="low"),obs("conflict",conf="low")],"low")
case("same layer twice possible",[obs("ealf"),obs("ealf")],"low")
case("support vs oppose",[obs("ealf"),obs("conflict",stance="opposes")],"uncertain")
case("uncertain obs present",[obs("ealf",conf="uncertain"),obs("conflict")],"uncertain")
case("single possible",[obs("ealf")],"low")
case("frequency 50 single layer",[obs("ealf",freq=50)],"low")
case("two possible + unclear low third layer",[obs("ealf"),obs("conflict"),obs("observing",conf="low",stance="unclear")],"possible")
case("opposes only two layers",[obs("ealf",stance="opposes"),obs("conflict",stance="opposes")],"low")
case("unclear only",[obs("ealf",stance="unclear")],"low")
case("three layers possible",[obs("ealf"),obs("conflict"),obs("observing")],"possible")
case("empty profile dimension",[],"low")
valid=[]
for name,fn in [("unknown layer",lambda:obs("nope")),("empty evidence",lambda:Observation(layer="ealf",dimension="anger",evidence="  ")),
                ("bad confidence",lambda:obs("ealf",conf="high")),("bad EALF dimension",lambda:obs("ealf",dim="narcissism")),
                ("frequency 0",lambda:obs("ealf",freq=0)),("empty alternatives+context accepted",lambda:obs("ealf"))]:
    try: fn(); valid.append({"case":name,"raised":False})
    except ValueError as e: valid.append({"case":name,"raised":True,"error":str(e)})
R["bridge_conformance"]={"cases":cases,"validation":valid,
  "pass":f"{sum(c['pass'] for c in cases)}/{len(cases)}"}

json.dump(R, open("evaluation/fpfn-results.json","w"), indent=1, default=str)
print(json.dumps({k:v for k,v in R.items() if not k.endswith("errors") and k!="probes"},indent=1,default=str)[:12000])
