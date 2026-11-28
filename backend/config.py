import os


def env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


MAX_REQUEST_BYTES = env_int("MAX_REQUEST_BYTES", 7 * 1024 * 1024)
MAX_RESUME_BYTES = env_int("MAX_RESUME_BYTES", 5 * 1024 * 1024)
MAX_JOB_DESCRIPTION_CHARS = env_int("MAX_JOB_DESCRIPTION_CHARS", 20_000)
MAX_PDF_PAGES = env_int("MAX_PDF_PAGES", 20)
    

def require_supabase_config() -> tuple[str, str]:
    url = os.getenv("SUPABASE_URL")
    service_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not service_key:
        raise RuntimeError("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required for saved reviews.")
    return url.rstrip("/"), service_key


def frontend_origins() -> list[str]:
    configured = os.getenv("FRONTEND_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    return [origin.strip() for origin in configured.split(",") if origin.strip()]
