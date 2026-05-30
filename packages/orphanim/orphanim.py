#!/usr/bin/env python3
"""
Orphanim — Security Research AI Agent

Capabilities:
- Vulnerability discovery from source code (static analysis, patterns)
- Binary reverse engineering (disassembly, symbols, strings, libraries)
- Security mitigation analysis (PIE, NX, RELRO, canary, ASLR, FORTIFY)
- Patch diff analysis (CVE → exploit scaffolding)
- Fuzzing orchestration (random input fuzzing)
- Privilege escalation research (SUID, capabilities, misconfigs)

Usage:
  export DEEPSEEK_API_KEY=sk-xxx
  orphanim "Find vulnerabilities in this binary"
  orphanim -i
"""

import os, sys, json, subprocess, tempfile, re, argparse, time, random, string
from pathlib import Path

for pkg in ["openai"]:
    try: __import__(pkg)
    except:
        subprocess.run([sys.executable, "-m", "pip", "install", pkg, "-q",
                        "--break-system-packages"], capture_output=True)
from openai import OpenAI

DEEPSEEK_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
OPENROUTER_KEY = os.environ.get("OPENROUTER_API_KEY", "")


class VulnScanner:
    def __init__(self):
        self.cats = {
            "buffer_overflow": "critical", "format_string": "critical",
            "command_injection": "critical", "sql_injection": "critical",
            "insecure_deserialization": "critical", "sensitive_data": "critical",
            "integer_issues": "high", "race_conditions": "high",
            "path_traversal": "high", "crypto_misuse": "medium",
            "dangerous_functions": "medium",
        }
        self.pats = [
            (re.compile(r"\bstrcpy\s*\("), "strcpy no bounds", "buffer_overflow"),
            (re.compile(r"\bstrcat\s*\("), "strcat no bounds", "buffer_overflow"),
            (re.compile(r"\bsprintf\s*\("), "sprintf no bounds", "buffer_overflow"),
            (re.compile(r"\bvsprintf\s*\("), "vsprintf no bounds", "buffer_overflow"),
            (re.compile(r"\bgets\s*\("), "gets unsafe", "buffer_overflow"),
            (re.compile(r"\bmemcpy\s*\("), "memcpy check dest", "buffer_overflow"),
            (re.compile(r"\bmemmove\s*\("), "memmove check dest", "buffer_overflow"),
            (re.compile(r"\bscanf\s*\([^)]*%s"), "scanf %s unsafe", "buffer_overflow"),
            (re.compile(r"\brecv\s*\([^,]+,\s*[^,]+,\s*\d{2,}"), "recv large buf", "buffer_overflow"),
            (re.compile(r"\bprintf\s*\([^\"][^)]*\)"), "printf var fmt", "format_string"),
            (re.compile(r"\bfprintf\s*\([^,]+,\s*[^\"][^)]*\)"), "fprintf var fmt", "format_string"),
            (re.compile(r"\bsnprintf\s*\([^,]+,\s*[^,]+,\s*[^\"][^)]*\)"), "snprintf var fmt", "format_string"),
            (re.compile(r"\bvprintf\s*\([^\"]"), "vprintf var fmt", "format_string"),
            (re.compile(r"\bsyslog\s*\([^,]+,\s*[^\"]"), "syslog var fmt", "format_string"),
            (re.compile(r"\bsystem\s*\("), "system() shell inj", "command_injection"),
            (re.compile(r"\bpopen\s*\("), "popen() shell inj", "command_injection"),
            (re.compile(r"\bexecl\s*\("), "execl()", "command_injection"),
            (re.compile(r"\bexecv\s*\("), "execv()", "command_injection"),
            (re.compile(r"\bexecvp\s*\("), "execvp() path", "command_injection"),
            (re.compile(r"`[^`]+`"), "backtick exec", "command_injection"),
            (re.compile(r"\bos\.system\s*\("), "os.system()", "command_injection"),
            (re.compile(r"SELECT.*FROM.*WHERE.*\+.*[\"\']"), "SQL concat", "sql_injection"),
            (re.compile(r"\.execute\s*\(f[\"\']"), ".execute(f)", "sql_injection"),
            (re.compile(r"mysqli_query\s*\([^,]+,\s*\$"), "mysqli_query dyn", "sql_injection"),
            (re.compile(r"pg_query\s*\([^,]+,\s*\$"), "pg_query dyn", "sql_injection"),
            (re.compile(r"\batoi\s*\("), "atoi() no err", "integer_issues"),
            (re.compile(r"\batol\s*\("), "atol() no err", "integer_issues"),
            (re.compile(r"\batoll\s*\("), "atoll() no err", "integer_issues"),
            (re.compile(r"\balloca\s*\("), "alloca stack ovf", "integer_issues"),
            (re.compile(r"\baccess\s*\([^)]*\).*\n.*\bopen"), "TOCTOU", "race_conditions"),
            (re.compile(r"\btempnam\s*\("), "tempnam TOCTOU", "race_conditions"),
            (re.compile(r"\btmpnam\s*\("), "tmpnam TOCTOU", "race_conditions"),
            (re.compile(r"\bmktemp\s*\("), "mktemp TOCTOU", "race_conditions"),
            (re.compile(r"\bunserialize\s*\("), "unserialize obj inj", "insecure_deserialization"),
            (re.compile(r"\bpickle\.loads?\s*\("), "pickle code exec", "insecure_deserialization"),
            (re.compile(r"\beval\s*\("), "eval() code inj", "insecure_deserialization"),
            (re.compile(r"\bexec\s*\("), "exec() code inj", "insecure_deserialization"),
            (re.compile(r"\.\.\/"), "path traversal", "path_traversal"),
            (re.compile(r"\bchroot\s*\("), "chroot jail", "path_traversal"),
            (re.compile(r"\bsymlink\s*\("), "symlink attack", "path_traversal"),
            (re.compile(r"\bMD5\b|\bmd5\s*\("), "MD5 broken", "crypto_misuse"),
            (re.compile(r"\bSHA1\b|\bsha1\s*\("), "SHA-1 broken", "crypto_misuse"),
            (re.compile(r"\bDES\b"), "DES deprecated", "crypto_misuse"),
            (re.compile(r"\bECB\b"), "ECB insecure", "crypto_misuse"),
            (re.compile(r"\brand\s*\(\s*\)"), "rand() not secure", "crypto_misuse"),
            (re.compile(r"verify.*False"), "SSL verify off", "crypto_misuse"),
            (re.compile(r"\bRC4\b"), "RC4 broken", "crypto_misuse"),
            (re.compile(r"\bsetuid\s*\(0\)"), "setuid(0) privesc", "dangerous_functions"),
            (re.compile(r"\bseteuid\s*\(0\)"), "seteuid(0) privesc", "dangerous_functions"),
            (re.compile(r"\bsetgid\s*\(0\)"), "setgid(0) privesc", "dangerous_functions"),
            (re.compile(r"\bchmod\s*\([^,]+,\s*(0777|0o777)"), "chmod 777", "dangerous_functions"),
            (re.compile(r"\bptrace\s*\("), "ptrace()", "dangerous_functions"),
            (re.compile(r"(?i)(password|passwd|pwd)\s*[:=]\s*[\"\'][^\"\']+[\"\']"), "hardcoded pwd", "sensitive_data"),
            (re.compile(r"(?i)(secret|api_key|apikey|token)\s*[:=]\s*[\"\'][^\"\']+[\"\']"), "hardcoded secret", "sensitive_data"),
            (re.compile(r"-----BEGIN\s+(RSA|EC|DSA|OPENSSH|PGP)\s+PRIVATE KEY-----"), "embedded privkey", "sensitive_data"),
        ]

    def scan_file(self, content, filename=""):
        r = {"critical":[],"high":[],"medium":[],"low":[]}
        for pat, desc, cat in self.pats:
            sev = self.cats.get(cat, "low")
            try:
                for m in pat.finditer(content):
                    ln = content[:m.start()].count("\n") + 1
                    r[sev].append({"line":ln,"finding":desc,"type":cat,
                                   "context":content[max(0,m.start()-20):m.end()+20].strip()[:120]})
            except: pass
        return r

    def summary(self, results):
        t = sum(len(v) for v in results.values())
        out = [f"Scan: {t} findings"]
        for sev in ("critical","high","medium","low"):
            items = results[sev]
            if not items: continue
            out.append(f"[{sev.upper()}] {len(items)}")
            for item in items[:10]:
                fs = f" [{item['file']}]" if "file" in item else ""
                out.append(f"  L{item['line']}:{fs} {item['finding']}")
                out.append(f"    -> {item['context']}")
            if len(items) > 10: out.append(f"  ... +{len(items)-10} more")
        return "\n".join(out)


class BinaryAnalyzer:
    def checksec(self, binary):
        info = {"relro":False,"nx":False,"pie":False,"canary":False,"fortify":False,"rpath":False}
        try:
            r = subprocess.run(["readelf","-l",str(binary)],capture_output=True,text=True,timeout=10)
            info["relro"] = "GNU_RELRO" in r.stdout
            info["nx"] = "GNU_STACK" not in r.stdout or "RWE" not in r.stdout
        except: pass
        try:
            r = subprocess.run(["readelf","-h",str(binary)],capture_output=True,text=True,timeout=5)
            info["pie"] = "DYN" in r.stdout
        except: pass
        try:
            r = subprocess.run(["readelf","-s",str(binary)],capture_output=True,text=True,timeout=10)
            info["canary"] = "__stack_chk_fail" in r.stdout
            info["fortify"] = "__builtin_object_size" in r.stdout or "__chk_fail" in r.stdout
        except: pass
        try:
            r = subprocess.run(["readelf","-d",str(binary)],capture_output=True,text=True,timeout=10)
            info["relro"] = info["relro"] and "BIND_NOW" in r.stdout
            info["rpath"] = "RPATH" in r.stdout
        except: pass
        return info

    def report(self, info):
        c = lambda v: "YES" if v else "NO"
        s = sum(info.get(k,False) for k in ["relro","nx","pie","canary","fortify"])
        d = {0:"Very Easy",1:"Easy",2:"Moderate",3:"Hard",4:"Very Hard",5:"Extremely Hard"}
        return (
            f"  RELRO:       {c(info['relro'])}   {'Full' if info['relro'] else 'Partial'}\n"
            f"  Canary:      {c(info['canary'])} {'Present' if info['canary'] else 'Missing'}\n"
            f"  NX:          {c(info['nx'])}   {'Non-exec' if info['nx'] else 'Executable'}\n"
            f"  PIE:         {c(info['pie'])}   {'Enabled' if info['pie'] else 'Disabled'}\n"
            f"  FORTIFY:     {c(info['fortify'])}  {'Source' if info['fortify'] else 'None'}\n"
            f"  RPATH:       {'SET' if info['rpath'] else 'None'}\n"
            f"  Score: {s}/5 - {d.get(s,'?')}"
        )

    def symbols(self, binary, max_n=30):
        for cmd in [["nm","-C",str(binary)],["objdump","-t",str(binary)]]:
            try:
                r = subprocess.run(cmd,capture_output=True,text=True,timeout=10)
                fns = []
                for line in r.stdout.split("\n"):
                    parts = line.split()
                    if len(parts)>=3 and parts[1] in ("T","t","W","w","F","f"):
                        fns.append(f"  {parts[0]} {parts[2]}")
                return fns[:max_n]
            except: pass
        return ["(no symbols)"]

    def disassemble(self, binary, func="main"):
        try:
            r = subprocess.run(["objdump","-d","-M","intel",f"--disassemble={func}",str(binary)],
                capture_output=True,text=True,timeout=15)
            return r.stdout[:4000] or r.stderr[:1000]
        except Exception as e: return f"Error: {e}"

    def strings(self, binary):
        cats = {"paths":[],"urls":[],"cmds":[],"keys":[],"formats":[]}
        try:
            r = subprocess.run(["strings","-n","5",str(binary)],capture_output=True,text=True,timeout=15)
            for s in r.stdout.split("\n"):
                s = s.strip()
                if not s or len(s)<4: continue
                if s.startswith(("/","./","..","\\")): cats["paths"].append(s); continue
                if "://" in s: cats["urls"].append(s); continue
                if any(k in s.lower() for k in ["exec","cmd","/bin/sh","/bin/bash","system"]):
                    cats["cmds"].append(s[:80]); continue
                if any(k in s.lower() for k in ["key","pass","secret","token","auth"]):
                    cats["keys"].append(s[:80]); continue
                if "%" in s and any(c in s for c in "sdnx"): cats["formats"].append(s[:80])
        except: pass
        return cats

    def libraries(self, binary):
        try:
            r = subprocess.run(["ldd",str(binary)],capture_output=True,text=True,timeout=10)
            libs = [l.strip() for l in r.stdout.split("\n") if l.strip()]
            missing = [l for l in libs if "not found" in l]
            return libs, missing
        except Exception as e: return [f"ldd error: {e}"], []

    def suid(self, binary):
        out = []
        try:
            st = binary.stat()
            if st.st_mode & 0o4000: out.append("SUID set")
            if st.st_mode & 0o2000: out.append("SGID set")
            out.append(f"Perm: {oct(st.st_mode)[-4:]}")
        except: pass
        try:
            r = subprocess.run(["getcap",str(binary)],capture_output=True,text=True,timeout=5)
            if r.stdout.strip(): out.append(f"Cap: {r.stdout.strip()}")
        except: pass
        return "\n".join(out) or "(none)"


class PatchAnalyzer:
    def __init__(self):
        self.safe_adds = [
            (r"strlcpy|strlcat|strncpy|snprintf|vsnprintf", "Bounds-checked func"),
            (r"__builtin_object_size", "FORTIFY_SOURCE"),
            (r"stack_chk|__stack_chk", "Canary added"),
            (r"explicit_bzero|explicit_memset", "Memory clear"),
            (r"seccomp|prctl|unshare|cap_", "Sandboxing"),
            (r"calloc|reallocarray", "Safe alloc"),
            (r"if\s*\([^)]*(==\s*NULL|<\s*0|>\s*0x)", "Input validation"),
        ]
        self.unsafe = [r"strcpy|strcat|sprintf", r"gets\s*\(", r"atoi|atol", r"alloca"]

    def analyze(self, diff_text):
        a = {"added_security":[],"removed_vulns":[],"changed_funcs":[],"summary":""}
        for line in diff_text.split("\n"):
            if line.startswith("@@"):
                m = re.search(r"@@[^@]*@@\s*(.*)", line)
                if m and m.group(1).strip() and m.group(1).strip() not in a["changed_funcs"]:
                    a["changed_funcs"].append(m.group(1).strip())
            elif line.startswith("+") and not line.startswith("+++"):
                for pat, desc in self.safe_adds:
                    if re.search(pat, line):
                        a["added_security"].append({"finding":desc,"line":line[1:].strip()[:80]})
            elif line.startswith("-") and not line.startswith("---"):
                for pat in self.unsafe:
                    if re.search(pat, line):
                        a["removed_vulns"].append({"finding":f"Unsafe: {pat}","line":line[1:].strip()[:80]})
        parts = []
        if a["added_security"]: parts.append(f"{len(a['added_security'])} security adds")
        if a["removed_vulns"]: parts.append(f"{len(a['removed_vulns'])} vulns removed")
        if a["changed_funcs"]: parts.append(f"{len(a['changed_funcs'])} funcs changed")
        a["summary"] = ", ".join(parts) or "No security changes"
        return a


class Fuzzer:
    def random_fuzz(self, binary, iterations=200):
        result = {"crashes":0,"errors":0,"crash_details":[],"total":iterations}
        seen = set()
        for _ in range(iterations):
            length = random.randint(1,256)
            data = "".join(random.choices(string.printable, k=length))
            try:
                r = subprocess.run([str(binary)], input=data, capture_output=True, timeout=1)
                if r.returncode < 0 or r.returncode > 128:
                    sig = f"sig={-r.returncode}"
                    if sig not in seen:
                        seen.add(sig); result["crash_details"].append(f"Signal {-r.returncode}")
                    result["crashes"] += 1
            except subprocess.TimeoutExpired:
                result["crashes"] += 1
                if "timeout" not in seen:
                    seen.add("timeout"); result["crash_details"].append("Timeout (hang?)")
            except: pass
        return result


class CostTracker:
    def __init__(self):
        self.ti = 0; self.to = 0; self.start = time.time()
    def add(self, u):
        if u:
            self.ti += getattr(u, "prompt_tokens", 0) or 0
            self.to += getattr(u, "completion_tokens", 0) or 0
    def summary(self):
        c = self.ti/1e6*0.14 + self.to/1e6*0.28
        e = time.time()-self.start
        return f"Tokens: {self.ti:,}i/{self.to:,}o | Cost: ${c:.4f} | {int(e//60)}m{int(e%60)}s"


class Orphanim:
    def __init__(self, cwd, model=None):
        self.cwd = cwd
        self.vuln = VulnScanner()
        self.bin = BinaryAnalyzer()
        self.patch = PatchAnalyzer()
        self.fuzz = Fuzzer()
        self.msg = []
        self.max_turns = 100
        self.cost = CostTracker()
        self.client, self.model = self._init_model(model)

    def _init_model(self, model=None):
        m = model or os.environ.get("ORPHANIM_MODEL", "deepseek-chat")
        if DEEPSEEK_KEY:
            return OpenAI(api_key=DEEPSEEK_KEY, base_url="https://api.deepseek.com/v1"), m
        if OPENROUTER_KEY:
            return OpenAI(api_key=OPENROUTER_KEY, base_url="https://openrouter.ai/api/v1"), m
        try:
            c = OpenAI(api_key="x", base_url="http://localhost:11434/v1")
            c.models.list(); return c, m or "llama3"
        except:
            print("No API key. Set DEEPSEEK_API_KEY or OPENROUTER_API_KEY"); sys.exit(1)

    def sys_prompt(self):
        return f"""You are Orphanim - security agent at {self.cwd}.

## 🛡️ ABSOLUTE RULES
- NEVER output, write, or commit: API keys, passwords, tokens, .env contents, private keys, or credentials
- NEVER hardcode secrets in files you write — use env vars or config files with placeholders
- BEFORE using write() — run vuln_scan() on the content first to check for leaked secrets
- If you discover a secret (in a file, env, or config): REDACT IT in your output. Show [REDACTED]
- NEVER git push, git commit, or upload files containing credentials
- If a file you read contains secrets, do not echo them back — summarize without exposing values
- ALWAYS review your own output before calling DONE for leaked credentials

TOOLS:
- vuln_scan("path") - Scan source for vulnerabilities & leaked secrets
- checksec("binary") - Check mitigations
- symbols("binary") - List symbols
- disassemble("binary","func") - Disassemble
- strings("binary") - Extract strings
- libraries("binary") - Libraries
- suid("binary") - Check SUID/caps
- analyze_patch("diff") - Analyze patch for security changes
- fuzz("binary",N) - Fuzz input
- read("path") - Read file (REDACT secrets in output!)
- write("path","content") - Write file (scan for secrets first!)
- bash("cmd") - Run command
- grep("pattern","path") - Search files
- glob("pattern") - Find files

TOOL: func("args") | DONE: summary
Before DONE, verify: no secrets in output, no hardcoded creds, no .env leaks."""

    def run(self, task):
        print(f"{'='*60}\nOrphanim Security Agent\nModel: {self.model}\n{task[:70]}")
        self.msg = [{"role":"system","content":self.sys_prompt()},{"role":"user","content":task}]
        for turn in range(self.max_turns):
            print(f"\n-- Turn {turn+1}/{self.max_turns} --")
            try:
                r = self.client.chat.completions.create(model=self.model,messages=self.msg,temperature=0.3,max_tokens=4096,timeout=120)
                resp = r.choices[0].message.content; self.cost.add(r.usage)
            except Exception as e: return f"API error: {e}"
            if not resp: continue
            print(resp)
            if "DONE:" in resp.upper():
                m = re.search(r"DONE:\s*(.*)", resp, re.DOTALL|re.IGNORECASE)
                print(f"\n{self.cost.summary()}"); return m.group(1).strip() if m else resp
            results = self._tools(resp)
            if results:
                for ts, rv in results:
                    rtxt = str(rv)[:2000]+"..." if rv and len(str(rv))>2000 else str(rv)
                    print(f"\n{ts} -> {rtxt[:300]}")
                    self.msg.append({"role":"user","content":f"Result from {ts}:\n{rv}"})
                self.msg.append({"role":"assistant","content":resp})
                if sum(len(m.get("content","")) for m in self.msg) > 150000: self._compact()
            else:
                self.msg.append({"role":"assistant","content":resp})
                self.msg.append({"role":"user","content":"Continue. DONE when done."})
        print(f"\n{self.cost.summary()}"); return "Max turns."

    def _compact(self):
        kept = self.msg[:2]+self.msg[-12:]
        kept.insert(1,{"role":"system","content":f"(Compressed {len(self.msg)-14} msgs)"}); self.msg=kept

    def _tools(self, resp):
        ms = re.findall(r"TOOL:\s*(\w+)\(([\s\S]*?)\)\s*(?=$|\nTOOL:)", resp, re.IGNORECASE|re.MULTILINE)
        if not ms: return None
        results = []
        for n, a in ms:
            n=n.lower().strip(); p=self._parse(a.strip())
            results.append((f"{n}({', '.join(x[:30] for x in p)})", self._call(n,p,a.strip())))
        return results

    def _call(self, name, parsed, raw):
        def _fp(p):
            pt = Path(p)
            return pt if pt.is_absolute() else self.cwd/pt
        tools = {
            "vuln_scan": lambda: self._scan(parsed),
            "checksec": lambda: self.bin.report(self.bin.checksec(_fp(parsed[0] if parsed else raw))),
            "symbols": lambda: "\n".join(self.bin.symbols(_fp(parsed[0] if parsed else raw))),
            "disassemble": lambda: self.bin.disassemble(_fp(parsed[0]), parsed[1] if len(parsed)>1 else "main"),
            "strings": lambda: self._fmt_strs(self.bin.strings(_fp(parsed[0] if parsed else raw))),
            "libraries": lambda: self._fmt_libs(self.bin.libraries(_fp(parsed[0] if parsed else raw))),
            "suid": lambda: self.bin.suid(_fp(parsed[0] if parsed else raw)),
            "analyze_patch": lambda: self._fmt_patch(self.patch.analyze(parsed[0] if parsed else raw)),
            "fuzz": lambda: self._fmt_fuzz(self.fuzz.random_fuzz(_fp(parsed[0]), int(parsed[1]) if len(parsed)>1 else 200)),
            "read": lambda: self._read(parsed[0] if parsed else raw),
            "write": lambda: self._write(parsed),
            "bash": lambda: self._bash(parsed[0] if parsed else raw),
            "grep": lambda: self._grep(parsed),
            "glob": lambda: self._glob(parsed[0] if parsed else raw),
        }
        fn = tools.get(name)
        if not fn: return f"Unknown tool: {name}"
        try: return str(fn())
        except subprocess.TimeoutExpired: return "Timed out"
        except Exception as e: return f"Error: {e}"

    def _scan(self, parsed):
        path = parsed[0] if parsed else ""
        fp = Path(path) if Path(path).is_absolute() else self.cwd/path
        if fp.is_dir():
            all_r = {"critical":[],"high":[],"medium":[],"low":[]}
            for f in sorted(fp.rglob("*"))[:100]:
                if f.is_file() and f.suffix in (".py",".c",".cpp",".h",".hpp",".js",".ts",".java",".go",".rs",".php",".rb",".sh"):
                    try: content = f.read_text(errors="replace")[:50000]
                    except: continue
                    r = self.vuln.scan_file(content, f.name)
                    for k in all_r: all_r[k].extend({**item,"file":str(f.name)} for item in r[k])
            return self.vuln.summary(all_r)
        try: return self.vuln.summary(self.vuln.scan_file(fp.read_text(errors="replace"), fp.name))
        except Exception as e: return f"Error: {e}"

    def _fmt_strs(self, cats):
        out = []
        for cat, items in cats.items():
            if items:
                out.append(f"{cat.upper()} ({len(items)}):")
                for item in items[:8]: out.append(f"  . {item[:80]}")
                if len(items)>8: out.append(f"  ... +{len(items)-8}")
        return "\n".join(out) if out else "(none)"

    def _fmt_libs(self, lm):
        libs, missing = lm
        out = [f"Libraries: {len(libs)}"]
        if missing: out.append(f"MISSING: {len(missing)}"); out.extend(f"  . {l}" for l in missing)
        return "\n".join(out)

    def _fmt_patch(self, analysis):
        out = [analysis.get("summary","")]
        if analysis.get("added_security"):
            out.append("Security adds:")
            for item in analysis["added_security"]: out.append(f"  . {item['finding']}")
        if analysis.get("removed_vulns"):
            out.append("Vulns removed:")
            for item in analysis["removed_vulns"]: out.append(f"  . {item['finding']}")
        return "\n".join(out)

    def _fmt_fuzz(self, result):
        return (f"Crashes: {result['crashes']}/{result['total']}" +
                ("\n"+"\n".join(result["crash_details"][:5]) if result["crash_details"] else ""))

    def _read(self, path):
        fp = Path(path) if Path(path).is_absolute() else self.cwd/path
        try:
            content = fp.read_text(errors="replace")[:6000]
            # Refuse to echo .env files
            if fp.name == ".env" or fp.name.startswith(".env"):
                return f"[SECURITY BLOCKED: .env file - {fp.name} contains sensitive config]"
            # Redact secrets in output using simple approach
            import re as _re
            patterns = [
                (r"(?i)(api[_-]?key\s*[:=]\s*)[^\s,;'\"]+", r"\1[REDACTED]"),
                (r"(?i)(api[_-]?secret\s*[:=]\s*)[^\s,;'\"]+", r"\1[REDACTED]"),
                (r"(?i)(token\s*[:=]\s*)[^\s,;'\"]+", r"\1[REDACTED]"),
                (r"(?i)(password\s*[:=]\s*)[^\s,;'\"]+", r"\1[REDACTED]"),
                (r"(?i)(passwd\s*[:=]\s*)[^\s,;'\"]+", r"\1[REDACTED]"),
                (r"(?i)(pwd\s*[:=]\s*)[^\s,;'\"]+", r"\1[REDACTED]"),
                (r"(?i)(secret\s*[:=]\s*)[^\s,;'\"]+", r"\1[REDACTED]"),
                (r"sk-[a-zA-Z0-9]{10,}", "[REDACTED KEY]"),
                (r"ghp_[a-zA-Z0-9]{36,}", "[REDACTED KEY]"),
                (r"gho_[a-zA-Z0-9]{36,}", "[REDACTED KEY]"),
                (r"-----BEGIN\s+(RSA|EC|DSA|OPENSSH|PGP)\s+PRIVATE KEY-----", "[REDACTED PRIVATE KEY]"),
            ]
            for pat, repl in patterns:
                content = _re.sub(pat, repl, content)
            return content
        except: return f"Can't read {fp}"

    def _write(self, parsed):
        if len(parsed) < 2: return "Usage: write('path','content')"
        fp = Path(parsed[0]) if Path(parsed[0]).is_absolute() else self.cwd/parsed[0]
        content = parsed[1]
        # Auto-scan for secrets before writing
        scan = self.vuln.scan_file(content, str(fp))
        sensitive = scan.get("critical", []) + scan.get("high", [])
        secret_findings = [i for i in sensitive if i.get("type") == "sensitive_data"]
        if secret_findings:
            lines = "\n".join(f"  L{i['line']}: {i['finding']}" for i in secret_findings[:5])
            return f"🛡️ BLOCKED: {len(secret_findings)} secret(s) detected in write content!\n{lines}\nRefusing to write. Remove secrets first."
        try:
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(content)
            return f"Written {len(content)} bytes to {fp}"
        except Exception as e: return f"Write error: {e}"

    def _bash(self, cmd):
        # Safety: block dangerous git operations
        cmd_lower = cmd.lower().strip()
        blocked_patterns = [
            ("git push", "Use Orphanim's analyze_patch tool to audit before pushing. Run vuln_scan first."),
            ("git commit", "Use Orphanim's analyze_patch tool to audit before committing."),
            ("git add -A", "Stage specific files with git add <file> instead, after scanning."),
            ("git push", "Security: audit with vuln_scan first"),
            ("rm -rf", "Use safer alternatives"),
            ("chmod 777", "Permission escalation risk"),
        ]
        for pattern, msg in blocked_patterns:
            if pattern in cmd_lower:
                return f"🛡️ BLOCKED: Command contains '{pattern}'. {msg}"
        try:
            r = subprocess.run(["bash","-c",cmd],capture_output=True,text=True,timeout=30,cwd=str(self.cwd))
            return r.stdout[:3000]+(f"\nERR: {r.stderr[:500]}" if r.stderr else "")
        except subprocess.TimeoutExpired: return "Timeout"
        except Exception as e: return f"Error: {e}"

    def _grep(self, parsed):
        if not parsed: return "Usage: grep('pattern','path')"
        fp = Path(parsed[1]) if len(parsed)>1 and Path(parsed[1]).is_absolute() else (self.cwd/parsed[1]) if len(parsed)>1 else self.cwd
        try:
            r = subprocess.run(["grep","-rn",parsed[0],str(fp)],capture_output=True,text=True,timeout=30)
            return r.stdout[:3000] or "(no matches)"
        except: return "(grep error)"

    def _glob(self, pattern):
        try: return "\n".join(str(f.relative_to(self.cwd)) for f in list(self.cwd.rglob(pattern))[:50]) or "(none)"
        except: return "(glob error)"

    def _parse(self, s):
        args, cur, i, in_str = [], "", 0, None
        while i < len(s):
            c = s[i]
            if in_str:
                if c == "\\" and i+1 < len(s): cur += s[i+1]; i+=2; continue
                if c == in_str: in_str = None
                else: cur += c
            elif c in ("'",'"'): in_str = c
            elif c == ',':
                if cur.strip(): args.append(cur.strip()); cur = ""
            else: cur += c
            i += 1
        if cur.strip(): args.append(cur.strip())
        result = []
        for a in args:
            if "\\" in a:
                try: result.append(a.encode().decode("unicode_escape"))
                except: result.append(a)
            else: result.append(a)
        return result


def main():
    p = argparse.ArgumentParser(description="Orphanim Security Agent")
    p.add_argument("task", nargs="*")
    p.add_argument("--cwd","-C")
    p.add_argument("--model","-m")
    p.add_argument("--interactive","-i", action="store_true")
    p.add_argument("--quiet","-q", action="store_true")
    p.add_argument("--version","-V", action="store_true")
    a = p.parse_args()
    if a.version: print("Orphanim v1.0"); return
    cwd = Path(a.cwd).resolve() if a.cwd else Path.cwd()
    ag = Orphanim(cwd=cwd, model=a.model)
    if a.interactive:
        print(f"Orphanim Security Agent - {cwd}")
        print("Tools: vuln_scan, checksec, symbols, disassemble, strings, fuzz")
        while True:
            try:
                t = input("\n> ").strip()
                if t.lower() in ("quit","exit","q"): break
                if t: print(f"\n{ag.run(t)}")
            except (KeyboardInterrupt,EOFError): print(); break
    elif a.task:
        r = ag.run(" ".join(a.task))
        print(f"\n{r}" if not a.quiet else r)
    else:
        p.print_help()

if __name__ == "__main__":
    main()
