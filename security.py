import re
import logging

# ロギングの設定
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def scan_code(code: str) -> tuple[bool, str]:
    """
    生成されたコードに危険なワードが含まれていないか静的解析を行う。
    違反がある場合は (False, matched_pattern) を返す。
    """
    danger_patterns = [
        r"import\s+os",
        r"from\s+os\s+import",
        r"import\s+sys",
        r"from\s+sys\s+import",
        r"import\s+subprocess",
        r"from\s+subprocess\s+import",
        r"eval\s*\(",
        r"exec\s*\(",
        r"__import__",
        r"getattr\s*\(",
        r"setattr\s*\(",
        r"shutil",
        r"pathlib",
        r"socket"
    ]
    
    combined_pattern = re.compile("|".join(danger_patterns), re.IGNORECASE)
    
    match = combined_pattern.search(code)
    if match:
        logger.warning(f"Security Violation detected: '{match.group()}' found in the generated code.")
        return False, match.group()
        
    return True, ""
