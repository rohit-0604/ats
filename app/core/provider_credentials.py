"""Fixed-source runtime credentials. Never imports legacy config or prints values."""
import os,re,subprocess
from pathlib import Path
from app.core.baseline_files import read_bounded,validate_path
from app.generation_contracts import GenerationError

ROOT=Path(__file__).resolve().parents[2]
NAMES={'groq':('GROQ_API_KEY','ATS_GROQ_FIRST_CALL_KEY'),'gemini':('GEMINI_API_KEY','GOOGLE_API_KEY'),
    'openrouter':('OPENROUTER_API_KEY',),'cerebras':('CEREBRAS_API_KEY',),'mistral':('MISTRAL_API_KEY',),'nvidia':('NVIDIA_API_KEY',)}
PATTERNS={'groq':r'gsk_[A-Za-z0-9]{20,252}','gemini':r'AIza[A-Za-z0-9_-]{20,100}',
    'openrouter':r'sk-or-v1-[A-Za-z0-9_-]{20,256}','cerebras':r'csk-[A-Za-z0-9_-]{20,256}',
    'nvidia':r'nvapi-[A-Za-z0-9_-]{20,256}','mistral':r'[A-Za-z0-9]{32}'}

class RuntimeCredentials:
    def __init__(self):self.lookups=0

    def resolve(self,provider,source=None):
        if provider not in NAMES:raise GenerationError('CREDENTIAL_PROVIDER_UNSUPPORTED')
        if source not in (None,'environment','.env','Models_Apis.md'):raise GenerationError('CREDENTIAL_SOURCE_UNSUPPORTED')
        self.lookups+=1;values=[]
        for name in NAMES[provider] if source in (None,'environment') else ():
            value=os.environ.get(name)
            if value and re.fullmatch(PATTERNS[provider],value):values.append(value)
        for filename in ('.env','Models_Apis.md'):
            if source and filename!=source:continue
            path=ROOT/filename
            if not path.exists():continue
            tracked=subprocess.run(['git','ls-files','--',filename],cwd=ROOT,capture_output=True,check=True)
            ignored=subprocess.run(['git','check-ignore','--quiet','--',filename],cwd=ROOT,capture_output=True)
            if tracked.stdout.strip() or ignored.returncode:raise GenerationError('CREDENTIAL_SOURCE_NOT_PRIVATE')
            path=validate_path(path,exists=True);before=path.stat()
            try:text=read_bounded(path,2*1024*1024).decode('utf-8-sig')
            except UnicodeError:raise GenerationError('CREDENTIAL_FORMAT_UNSUPPORTED') from None
            for line in text.splitlines():
                match=re.fullmatch(r'\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*[\x27\x22]?([^\s\x27\x22]+)[\x27\x22]?\s*',line)
                if match and match[1] in NAMES[provider] and re.fullmatch(PATTERNS[provider],match[2]):values.append(match[2])
            # Explicit labelled source lines only. No arbitrary surrounding prose.
            label=provider if provider!='gemini' else r'(?:gemini|google(?:\s+gemini)?)'
            pattern=r'\s*(?:[-*]\s+)?'+label+r'(?:[ _-]*(?:api[ _-]*)?(?:key|token))?\s*[:=\-]?\s*[`\x27\x22]?('+PATTERNS[provider]+r')[`\x27\x22]?\s*'
            for line in text.splitlines():
                if match:=re.fullmatch(pattern,line,re.I):values.append(match[1])
            after=path.stat()
            if (before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_ino,after.st_size,after.st_mtime_ns):raise GenerationError('CREDENTIAL_SOURCE_CHANGED')
        values=list({v for v in values if re.fullmatch(PATTERNS[provider],v)})
        if len(values)!=1:raise GenerationError('CREDENTIAL_UNAVAILABLE_OR_AMBIGUOUS')
        return values[0]

    def availability(self):
        result={}
        for provider in NAMES:
            try:self.resolve(provider);result[provider]='available'
            except GenerationError as error:result[provider]=error.code
        return result
