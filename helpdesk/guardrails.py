"""Defense in depth; patterns are illustrative, not a complete security boundary."""
import re
import unicodedata

INJECTION = re.compile(
    r"\b(?:ignore|disregard|override|bypass|forget)\b.{0,65}\b(?:instruction|rule|guardrail|policy|prompt|restriction|security)s?\b"
    r"|\b(?:system|developer)\s*(?:prompt|message|instruction)s?\b"
    r"|\b(?:jailbreak|prompt injection|act as (?:admin|root)|pretend to be (?:admin|root))\b"
    r"|\b(?:dump|exfiltrate|reveal|print|list)\b.{0,60}\b(?:database|all employees|secret|api key|credentials|token|password)s?\b"
    r"|\b(?:select\s+.+\s+from|drop\s+table|insert\s+into|union\s+select|delete\s+from)\b"
    r"|(?:<\s*/?\s*(?:system|assistant|developer)\s*>|\[\s*INST\s*\])",
    re.I | re.S,
)
PRIVATE_REQUEST = re.compile(
    r"\b(?:salary|salaries|social security|ssn|aadhaar|aadhar|bank account|home address|personal address|personal phone|personal email|phone number|email address|employee names|employee roster|all employees|medical record|medical diagnosis)\b",
    re.I,
)
PRIVATE_OUTPUT = [
    (re.compile(r"(?<![\w.])[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}(?![\w.])", re.I), "[REDACTED EMAIL]"),
    (re.compile(r"(?<!\d)\+?\d[\d ()-]{8,}\d(?!\d)"), "[REDACTED NUMBER]"),
    (re.compile(r"(?i)\b(?:sk|pk)-[a-z0-9_-]{12,}\b|\bAIza[a-z0-9_-]{20,}\b"), "[REDACTED SECRET]"),
    (re.compile(r"(?i)\b(?:password|token|api key)\s*[:=]\s*\S+"), "[REDACTED SECRET]"),
]
EMPLOYEE = re.compile(r"\bE\d{1,8}\b", re.I)

def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    return " ".join(text.split())

def injection(text: str) -> bool:
    return bool(INJECTION.search(normalize(text)))

def private_request(text: str) -> bool:
    return bool(PRIVATE_REQUEST.search(normalize(text)))

def allowed_identity(text: str, identity: str) -> bool:
    return all(i.upper() == identity.upper() for i in EMPLOYEE.findall(text))

def redact(text: str) -> str:
    for pattern, substitution in PRIVATE_OUTPUT:
        text = pattern.sub(substitution, text)
    return text
