"""Opt-in local playtest uploader. No embedded credentials or public fallback."""
import base64
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

REPOSITORY="saveme445/game-reports"
MAX_BYTES=10*1024*1024

class ReportUploadError(RuntimeError): pass

def gh_api(endpoint,method="GET",payload=None):
    args=["gh","api","--hostname","github.com","--method",method,endpoint]
    body=None
    if payload is not None:
        args.extend(["--input","-"])
        body=json.dumps(payload,ensure_ascii=False).encode("utf-8")
    env=dict(os.environ,GH_PROMPT_DISABLED="1")
    try:
        result=subprocess.run(args,input=body,capture_output=True,timeout=60,env=env,
                              creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    except FileNotFoundError: raise ReportUploadError("尚未安裝 GitHub CLI。") from None
    except subprocess.TimeoutExpired: raise ReportUploadError("GitHub 請求逾時，請先確認是否已上傳。") from None
    if result.returncode:
        # Do not include arbitrary CLI stderr or credentials in exported logs.
        raise ReportUploadError("GitHub 請求失敗，請確認登入、網路及私人回報庫權限。")
    try: return json.loads(result.stdout)
    except (ValueError,UnicodeError): raise ReportUploadError("GitHub 回應格式錯誤。") from None

def upload_report(path,description="",api=gh_api):
    path=Path(path)
    if not re.fullmatch(r"report_[0-9_]+\.zip",path.name):
        raise ReportUploadError("無效的回報檔名。")
    if path.stat().st_size>MAX_BYTES: raise ReportUploadError("回報超過 10 MiB，請保留本機檔案。")
    data=path.read_bytes()
    root="repos/"+REPOSITORY
    info=api(root)
    if info.get("full_name","").lower()!=REPOSITORY.lower() or info.get("private") is not True or not info.get("has_issues"):
        raise ReportUploadError("回報庫必須是指定的私人 Repository，並啟用 Issues；未上傳。")
    remote="reports/"+path.name
    digest=hashlib.sha256(data).hexdigest()
    uploaded=api(root+"/contents/"+remote,"PUT",{"message":"Add playtest report "+path.stem,"content":base64.b64encode(data).decode("ascii")})
    sha=uploaded.get("commit",{}).get("sha","")
    if not re.fullmatch(r"[0-9a-f]{40,64}",sha):
        raise ReportUploadError("檔案可能已上傳，但無法確認提交版本；請檢查回報庫。")
    link="https://github.com/"+REPOSITORY+"/blob/"+sha+"/"+remote
    # Check privacy again before the second write. Never automatically repeat a partial upload.
    try:
        if api(root).get("private") is not True:
            raise ReportUploadError("回報庫可見性已變更。")
        issue=api(root+"/issues","POST",{"title":"[Playtest] "+path.stem,
                  "body":"## 玩家描述\n\n"+(description[:4000] or "未填寫")+"\n\n## 診斷附件\n\n[完整 ZIP]("+link+")\n\nSHA-256: `"+digest+"`\n"})
    except Exception:
        raise ReportUploadError("ZIP 已上傳，但 Issue 未確認建立；請勿重複送出。檔案："+link) from None
    url=issue.get("html_url","")
    if not re.fullmatch(r"https://github\.com/saveme445/game-reports/issues/[0-9]+",url,re.I):
        raise ReportUploadError("Issue 可能已建立，但未取得有效連結。ZIP："+link)
    return url
