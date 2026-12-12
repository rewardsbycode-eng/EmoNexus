"""The Engine — human-language road: the phrasebook.

Deterministic: a translation is served only from phrasebook entries that a
person accepted (and whose acceptance names who confirmed it). Text is
translated segment by segment (one segment per line); a segment with no
accepted entry is refused as PHRASE_MISSING, never guessed.

Assistance advises; determinism decides (Principle 8): `propose` may run any
outside translator, an AI included, to *suggest* a translation for a missing
segment. The suggestion is stored as a pending proposal and receipted as
assistance; it is never used until a person accepts it (optionally edited).
After acceptance, the same input always gives the same output.

The proof on each run: every segment's source entry and who confirmed it;
where the reverse pair also holds an entry leading back to the exact source,
the round trip is reported as proven, otherwise as one-way.
"""
import json
import os
import shlex
import subprocess
import unicodedata

from .canon import sha256_text
from .errors import Refusal
from .fusion import check_lang
from .house import check_confirmed_by, check_house_names

FORMAT = "emonexus-phrasebook/1"


def _norm(s):
    return unicodedata.normalize("NFC", s.strip())


class Phrasebook:
    def __init__(self, project):
        self.project = project
        self.path = os.path.join(project.dir, "phrasebook.json")
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as f:
                self.data = json.load(f)
        else:
            self.data = {"format": FORMAT, "pairs": {}, "proposals": []}

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False, sort_keys=True)
            f.write("\n")

    @staticmethod
    def pair(src, dst):
        check_lang(src)
        check_lang(dst)
        if src == dst:
            raise Refusal("BAD_LANGUAGE_TAG", "source and target language are the same")
        return f"{src}>{dst}"

    def add(self, src, dst, source, target, confirmed_by, via="person"):
        key = self.pair(src, dst)
        source, target = _norm(source), _norm(target)
        if not source or not target or "\n" in source or "\n" in target:
            raise Refusal("PARSE_FAILED", "an entry is one non-empty line on each side")
        check_house_names(source, "phrase source")
        check_house_names(target, "phrase target")
        who = check_confirmed_by(confirmed_by, f"phrase {target!r}")
        self.data["pairs"].setdefault(key, {})[source] = {"text": target, "confirmed_by": who, "via": via}
        self.save()
        self.project.receipt("phrase_accepted", pair=key, source_sha256=sha256_text(source),
                             target_sha256=sha256_text(target), confirmed_by=who, via=via)
        return self.data["pairs"][key][source]

    def translate(self, text, src, dst):
        key = self.pair(src, dst)
        back = self.data["pairs"].get(self.pair(dst, src), {})
        table = self.data["pairs"].get(key, {})
        out, missing, segs = [], [], []
        for line in text.split("\n"):
            s = _norm(line)
            if not s:
                out.append(line)
                continue
            hit = table.get(s)
            if not hit:
                missing.append(s)
                continue
            rt = back.get(hit["text"], {}).get("text") == s
            out.append(hit["text"])
            segs.append({"source": s, "target": hit["text"], "confirmed_by": hit["confirmed_by"],
                         "round_trip": "proven" if rt else "one-way"})
        if missing:
            raise Refusal("PHRASE_MISSING", f"{key}: " + "; ".join(repr(m) for m in missing)
                          + " — add it with `emonexus phrase add`, or ask for a proposal with `emonexus phrase propose`")
        result = "\n".join(out)
        proof = {"route": f"human {key}", "source_sha256": sha256_text(text), "output_sha256": sha256_text(result),
                 "segments": segs,
                 "round_trip": "proven" if segs and all(x["round_trip"] == "proven" for x in segs) else "one-way",
                 "basis": "every segment comes from a phrasebook entry a person accepted"}
        self.project.receipt("translation_run", route=proof["route"], source_sha256=proof["source_sha256"],
                             output_sha256=proof["output_sha256"], round_trip=proof["round_trip"])
        return result, proof

    def propose(self, text, src, dst, command=None, proposal=None, assistant=None, timeout=120):
        key = self.pair(src, dst)
        text = _norm(text)
        if not text or "\n" in text:
            raise Refusal("PARSE_FAILED", "propose one line at a time")
        if command:
            argv = shlex.split(command)
            env = dict(os.environ, EMONEXUS_FROM=src, EMONEXUS_TO=dst)
            try:
                p = subprocess.run(argv, input=text.encode(), capture_output=True, timeout=timeout, env=env)
            except (OSError, subprocess.TimeoutExpired) as e:
                raise Refusal("RUNTIME_UNAVAILABLE", f"the proposer {argv[0]!r} could not run ({e})")
            if p.returncode != 0:
                raise Refusal("RUNTIME_UNAVAILABLE", f"the proposer exited {p.returncode}: {p.stderr.decode(errors='replace')[:200]}")
            proposal = p.stdout.decode("utf-8", "replace").strip().splitlines()[0] if p.stdout.strip() else ""
            assistant = assistant or argv[0]
        proposal = _norm(proposal or "")
        if not proposal:
            raise Refusal("PARSE_FAILED", "the proposal is empty")
        if not assistant:
            raise Refusal("NAME_INVALID", "say who or what proposed it (--assistant)")
        n = len(self.data["proposals"]) + 1
        self.data["proposals"].append({"n": n, "pair": key, "source": text, "proposal": proposal,
                                       "assistant": assistant, "status": "pending"})
        self.save()
        self.project.receipt("assistance_used", clash="PHRASE_MISSING", assistant=assistant,
                             proposal=f"#{n} {key}: {proposal}", outcome="pending a person's acceptance")
        return self.data["proposals"][-1]

    def accept(self, n, confirmed_by, edited=None):
        for p in self.data["proposals"]:
            if p["n"] == n and p["status"] == "pending":
                src, dst = p["pair"].split(">")
                text = _norm(edited) if edited else p["proposal"]
                entry = self.add(src, dst, p["source"], text, confirmed_by,
                                 via=f"proposal #{n} by {p['assistant']}" + (", edited" if edited else ""))
                p["status"] = "accepted" + (" (edited)" if edited else "")
                self.save()
                return entry
        raise Refusal("UNKNOWN_PROPOSAL", f"#{n}")

    def reject(self, n, by):
        for p in self.data["proposals"]:
            if p["n"] == n and p["status"] == "pending":
                p["status"] = f"rejected by {check_confirmed_by(by, 'rejection')}"
                self.save()
                self.project.receipt("proposal_rejected", n=n, by=by)
                return p
        raise Refusal("UNKNOWN_PROPOSAL", f"#{n}")
