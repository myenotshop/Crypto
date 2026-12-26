"""Read-only view model for Енот. All GitHub strings are rendered as plain text."""
import re
from datetime import datetime
from urllib.parse import quote

REPO = "myenotshop/Crypto"
WEB = "https://github.com/" + REPO + "/"
TASKS = "задачи.md"
STRATEGY = "проект/Штаб-3.1.md"
LAB = "внешние-материалы/енот-исследования/"
COURSE = LAB + "обучение-енота/Хомяк-навыки.md"
MODES = "проект/Режимы-Штаба.md"
FILES = [TASKS, STRATEGY, COURSE]
STUDY = "обсуждения/обучение/"
VIDEO = "обсуждения/видеолаборатория/"
VIDEO_PAIR = re.compile(r"ENOT-VIDEO-(ASK|ACK) (V0[1-9])")
VIDEO_STAGES = {
    "V01": "Сохранность текста и отметок времени",
    "V02": "Приём видео и проверка звуковой дорожки",
    "V03": "Распознавание речи и синхронизация с видео",
    "V04": "Движения курсора и изменения графика без речи",
    "V05": "Окно проверки видео, звука и текста",
    "V06": "Проверка качества и запуск на Windows",
    "V07": "Открыть свой урок без команд",
    "V08": "Сверить речь с графиком и продолжить после перерыва",
    "V09": "Проверить сборку для Стаса",
}
EXCHANGE = "обсуждения/обмен/"
MARK = re.compile(r"\[([^\]\n]+)\]\(([^)\n]+)\)")
CODE = r"[A-Z]{1,16}[0-9]{2,4}"
PAIR = re.compile(r"ENOT-SKR5-(ASK|ACK) ([A-Z0-9-]{1,48})")
LAST = re.compile(r"\((?:\.\./)?обсуждения/обмен/([A-Z0-9-]{1,48})-итог\.md\)")
SHA = re.compile("[a-f0-9]{40}")
def plain(text, limit=600):
    text = MARK.sub(r"\1", text)
    text = re.sub(r"https?://\S+|[\x00-\x08\x0b-\x1f\u202a-\u202e\u2066-\u2069]|\*\*|`", " ", text)
    text = re.sub(r"\b[a-f0-9]{40,64}\b", "", text)
    text = " ".join(text.split()).strip(" ·")
    return text if len(text) <= limit else text[:limit].rsplit(" ",1)[0].rstrip(".,") + "…"

def local_url(value, sha):
    if value.startswith(WEB):
        part = value[len(WEB):]
        if re.fullmatch(r"(?:tree|blob)/(?:main|[0-9a-f]{40})/[^\s?#\\]+(?:#[^\s]*)?|pull/\d+|commit/[0-9a-f]{40}",part):
            return value
        return ""
    value = value.removeprefix("../")
    if not re.fullmatch(r"[\w. /-]+(?:#[\w-]+)?", value) or ".." in value or value.startswith("/"):
        return ""
    return WEB+"blob/"+sha+"/"+quote(value,safe="/#")

def link_in(s,sha):
    return next((x for x in (local_url(m[2],sha) for m in MARK.finditer(s)) if x),"")

def agenda(text,sha):
    part = text.partition("## Пульт Штаба")[2]
    before,_,table = part.partition("### Выбор блока")
    table = table.split("### Передача блока")[0]
    rows, seen, goals = [],set(),[]
    for l in before.splitlines():
        cols = [x.strip() for x in l.strip("|").split("|")]
        if l.startswith("|") and len(cols)==3 and not cols[0].startswith(("-","Что проверяем")):
            goals.append([plain(cols[0]),plain(cols[1]),plain(cols[2]),link_in(cols[1],sha)])
    for l in table.splitlines():
        if not l.startswith("|"): continue
        cols=[x.strip() for x in l.strip().strip("|").split("|")]
        if cols[0].startswith(("Код и условия","-")): continue
        if len(cols)!=5: raise ValueError("columns")
        c,title,status,owner,need = map(plain,cols)
        if not re.fullmatch(CODE,c) or c in seen or not all([title,status,owner,need]):
            raise ValueError("row")
        seen.add(c)
        rows.append([c,title,status.lower(),owner,need,link_in(cols[1],sha) or link_in(cols[3],sha)])
    if not rows or "### Передача блока" not in part: raise ValueError("queue")
    aim = next((plain(x.split("[",1)[0].split("—",1)[-1],320) for x in before.splitlines()
                if x.startswith("**Ближайший общий результат")), "")
    decision = next((plain(x,360) for x in before.splitlines() if x.startswith(("**От Стаса","**Стас","**Нужно решение"))),"")
    return rows, goals, aim[:1].upper()+aim[1:], decision.split(". ")[0]+("." if ". " in decision else "")

def roadmap(s,sha):
    directions, details = [],{}
    groups = re.split(r"^### ",s.partition("## Направления развития")[2],flags=re.M)
    for g in groups[1:]:
        name,_,body=g.partition("\n")
        sections=re.split(r"^#### ",body,flags=re.M)
        prefixes=set()
        for block in sections[1:]:
            code,_,b=block.partition("\n")
            code=code.strip()
            if not re.fullmatch(CODE,code): continue
            if code in details: raise ValueError("duplicate")
            prefixes.add(code.rstrip("0123456789"))
            action,_,check=b.partition("**Проверка.**")
            action=re.sub(r"^\s*\*\*.*?\*\*\s*","",action).strip()
            target=link_in(check,sha)
            details[code]=[target,plain(action,800),plain(check.split("[Основание]")[0],850)]
        for prefix in sorted(prefixes):
            directions.append([prefix,plain(re.sub(r"^\d+\.\s*","",name)),plain(sections[0].strip().split("\n\n")[0])])
    return directions,details

def learning(doc):
    header=next((l for l in doc.splitlines() if l.startswith("**Действующее покрытие ")), "")
    rev=re.search(r"\bR\d+\b",header)
    stats=[]
    for pattern, label in [(r"письменн","Уроков в подробной сверке"),(r"размещени","Размещений рисунков"),(r"сегмент","Реплик с комментариями")]:
        m=re.search(r"(\d+)\s*/\s*(\d+)\s+"+pattern,header,re.I)
        if m and 0<=int(m[1])<=int(m[2]) and int(m[2])>0:
            stats.append([label,int(m[1]),int(m[2])])
    count=re.search(r"(\d+)\s+строк\w*\s+навык",header)
    skills=[(p[0],plain(p[-1]).lower()) for p in
            ([x.strip() for x in line.strip().strip("|").split("|")] for line in doc.splitlines())
            if re.fullmatch("HM-[A-Z0-9-]+",p[0])]
    n=len(skills)
    if (count and int(count[1])==n==len(set(k for k,_ in skills)) and n
        and all(st in ("не подтверждено","подтверждено независимо","независимо подтверждено") for _,st in skills)):
        stats.append(["Навыков с независимым зачётом",sum(st!="не подтверждено" for _,st in skills),n])
    return {"rev":rev[0] if rev else "", "stats":stats, "source":plain(header,510)}

def for_owner(text, label="Для Стаса"):
    """An optional plain-language sentence in a report, never an authority for its status."""
    m=re.search(r"(?:^|\n|[·.][ \t]+)\s*(?:\*\*)?"+re.escape(label)+r"(?:\*\*)?[ \t]*(?:—|[-:.])[ \t]*(?:\*\*)?[ \t]*([^\n]+)",text,re.I)
    if not m: return ""
    return plain(m[1].split(" · ")[0].split(" [№")[0],330)

def clean_post(text):
    text=re.split(r"(?im)^\s*(?:---+\s*)?_*Generated by \[?Claude Code(?=\W|_|$)",text)[0]
    return re.sub(r"(?im)^\s*---+\s*$","",text).strip()

def journal(t,sha):
    out=[]
    body=t.partition("## Продолжение работы")[2].split("\n## ")[0]
    for part in re.split(r"\n\s*\n",body):
        m=re.match(r"\*\*(\d\d?\.\d\d(?:\.\d{4})?) · (.+?)\*\*(.*)",part.strip(),re.S)
        if not m: continue
        hit=LAST.search(part)
        who=re.search(r"^\s*·\s*(Людочка|Светочка)\b",m[3])
        details=re.split(r"\[[^\]]+\]\([^)]*?-продолжение\.md\)\.?\s*",m[3],maxsplit=1)[-1]
        details=re.sub(r"^Ветка [^\n]*?[`][.]\s*", "",details)
        text=plain(details,410) or plain(m[2])
        out.append(dict(day=m[1],work=plain(m[2].split(" · ")[0],90),by=who[1] if who else "",
                    text=text,brief=for_owner(m[3]),
                    proof=for_owner(m[3],"Проверили на примере") if hit and "сборка" in m[2].lower() else "",
                    id=hit[1] if hit else "",url=local_url(EXCHANGE+hit[1]+"-итог.md",sha)
                    if hit else link_in(part,sha) or local_url(TASKS+"#продолжение-работы",sha)))
        if len(out)==12: break
    return out

def main_view(files,sha):
    if not SHA.fullmatch(sha): raise ValueError("revision")
    rows,goals,aim,decision=agenda(files[TASKS],sha)
    dirs,details=roadmap(files[STRATEGY],sha)
    if not dirs or not details: raise ValueError("plan")
    if set(details)-{c[0] for c in rows}: raise ValueError("truncated table")
    known={d[0] for d in dirs}
    status={c[0]:c[2] for c in rows}
    for row in rows:
        code,_,st,owner,deps,_=row
        group=code.rstrip("0123456789")
        if group not in known:
            dirs.append([group,group,"Сверить в очереди."])
            known.add(group)
        source,action,check=details.get(code,["","",""])
        free=(st=="свободно" and owner=="—" and bool(action and check) and
              (deps=="—" or all(status.get(k.strip())=="принято" for k in deps.split(","))))
        row.extend([source or local_url(STRATEGY+"#"+code.lower(),sha),action,check,free])
    return dict(sha=sha,cards=rows,dirs=dirs,goals=goals,aim=aim,decision=decision,
                course=learning(files.get(COURSE,"")),log=journal(files[TASKS],sha))

def pairs(prs, study=False):
    # Status of a PR on github.com is separate from the review outcome on main.
    results={}
    for p in prs:
        try:
            m=(VIDEO_PAIR if study=="video" else HM_PAIR if study else PAIR).fullmatch(p["title"])
            if not m or p.get("draft") is not False or p["user"]["login"].lower()!="myenotshop": continue
            role,code=m.groups()
            if p["head"]["repo"]["full_name"]!=REPO or p["base"]["ref"]!="main": continue
            prefix="enot-video-ask-" if study=="video" else "enot-hm-ask-" if study else "enot-ask-"
            if role=="ASK" and p["head"]["ref"]!=prefix+code: continue
            if role=="ACK" and not p["head"]["ref"].startswith("claude/"): continue
            no=int(p["number"])
            if no<=0: continue
            datetime.fromisoformat(p["created_at"].replace("Z","+00:00"))
            raw=clean_post((p.get("body") or "")[:6000])
            brief=for_owner(raw)
            raw=re.sub(r"(?im)^\s*(?:\*\*)?Для Стаса(?:\*\*)?\s*[—:.\-].*$","",raw).strip()
            if role=="ASK":
                raw=re.sub(r"^Светочка,\s*","",raw.strip())
            else:
                raw=re.sub(r"^Ответ на [^\n]+\n+","",raw.strip())
            item=results.setdefault(code,{"id":code})
            if role in item: item["duplicate"]=True
            item[role]=dict(num=no,text=plain(raw,350),brief=brief,when=p["created_at"],state=p.get("state"))
            tip=p["head"].get("sha","")
            if SHA.fullmatch(tip): item[role]["sha"]=tip
        except (KeyError,AttributeError,ValueError,TypeError): continue
    return sorted((i for i in results.values() if "ASK" in i),key=lambda i:i["ASK"]["num"],reverse=True)[:6 if study=="video" else 3]

def outcome_path(code,study=False):
    if not re.fullmatch("[A-Z0-9-]{1,48}",code): raise ValueError
    return (VIDEO if study=="video" else STUDY if study else EXCHANGE)+code+"-итог.md"

def video_report(code,doc,sha,item=None):
    """Read an outcome on main. When PR metadata is present, both heads must match."""
    first=doc.strip().split("\n",1)[0]
    if code not in VIDEO_STAGES or not re.match(r"^#\s+"+code+r"\s+·",first):
        return None
    if item is not None:
        for role in ("ASK","ACK"):
            pr=item.get(role,{})
            if (not pr.get("sha") or pr["sha"] not in doc or not pr.get("num") or
                    not re.search(re.escape(WEB+"pull/"+str(pr["num"]))+r"(?!\d)",doc)):
                return None
    blocked=bool(re.search(r"\b(?:blocked|заблокирован[ао]?|приостановлен[ао]?)\b",first,re.I))
    if not blocked and (re.search(r"\b(?:не завершен[ао]?|не завершён[ао]?|в работе|черновик|ожидание)\b",first,re.I)
                        or not re.search(r"\b(?:сверка|итог|closed|завершен[ао]?|завершён[ао]?|проверка)\b",first,re.I)):
        return None
    if item is None and (len(set(re.findall(re.escape(WEB+"pull/")+r"(\d+)",doc)))<2 or
                         len(set(re.findall(r"\b[a-f0-9]{40}\b",doc)))<2):
        return None
    brief=for_owner(doc) or for_owner(doc,"Итог") or for_owner(doc,"Результат")
    if not blocked and not brief and code=="V01" and all(w in doc for w in ("1104","теряются 29","побайтовую сборку")):
        brief="Сохранили все 1 104 реплики. При объединении по секундам потерялись бы 29. Звук и график оригинала ещё не проверены."
    return dict(id=code,status="blocked" if blocked else "reviewed",
                result=brief or "Опубликован отчёт о проверке. Подробности и ограничения — по ссылке.",
                url=local_url(outcome_path(code,"video"),sha))

def resolve(records,files,sha,study=False):
    result=[]
    for item in records:
        code=item["id"]
        path=outcome_path(code,study)
        doc=files.get(path,"")
        first=doc.strip().split("\n")[0].strip()
        entry=dict(item,status="asked",url="",result="")
        if item.get("duplicate") or ("ACK" in item and item["ACK"]["num"]<=item["ASK"]["num"]):
            entry["status"]="ambiguous"
        elif doc:
            entry["url"]=local_url(path,sha)
            entry["status"]="unknown"
            m=re.fullmatch(r"#\s+"+re.escape(code)+r"\s*·\s*(closed|blocked)",first,re.I)
            if study=="video":
                report=video_report(code,doc,sha,item)
                if report:entry.update(report)
            elif study and "ACK" in item and re.match(r"^#\s+"+re.escape(code)+r"(?=\s|$)",first):
                # A review is published only for this exact pair of source PRs.
                if all(re.search(r"/pull/"+str(item[k]["num"])+r"(?!\d)",doc)
                       and (not item[k].get("sha") or item[k]["sha"] in doc)
                       for k in ("ASK","ACK")):
                    entry["status"]="reviewed"
                    entry["result"]=review_summary(doc)
                    entry["lesson"]=lesson(first,code)
            elif m and not study:
                entry["status"]=m[1].lower()
                tail=doc.strip().split("\n\n")[-1].split("[Продолжение]")[0]
                entry["result"]=plain(tail,300)
                entry["brief"]=for_owner(doc)
        elif "ACK" in item: entry["status"]="answered"
        elif item["ASK"].get("state")!="open": entry["status"]="unknown"
        result.append(entry)
    return result

HM_PAIR = re.compile(r"ENOT-HM-(ASK|ACK) ([A-Z0-9-]{1,48})")

def lesson(header,code):
    title=plain(re.sub(r"^#\s*"+re.escape(code)+r"\s*[·—-]?\s*","",header),130)
    title=re.sub(r"^(?:Хомяк|итог сверки|сверка)\s*[·—-]?\s*","",title,flags=re.I)
    title=re.split(r"\s*·\s*\d{2}\.\d{2}\.\d{4}",title)[0]
    if title and title.lower() not in ("queued","ответ","closed"): return title
    m=re.fullmatch(r"HM-W(\d\d)(\d{1,2})",code)
    return m[1]+"."+m[2] if m else code

def review_summary(doc):
    for key in ("Для Стаса","Решение","Вывод для чтения без будущего","Вывод","Итог","Результат","Проверено"):
        s=for_owner(doc,key)
        if s:return s
    for part in doc.split("\n\n")[1:]:
        if re.match(r"^\*\*[А-ЯЁ].{4,100}?\*\* ",part) and not part.startswith(("**Продолжение","**Следующий","**Источники","**Границы")):
            return plain(part,330)
    return "Сверка с первоисточниками опубликована. Открой итог, чтобы увидеть найденные расхождения."

def recommendations(doc):
    # No speculative switches from free-form text, PR bodies or old journals.
    modes={}
    for line in doc.split("## Как обновлять")[0].splitlines():
        cols=[x.strip() for x in line.strip().strip("|").split("|")]
        if not line.startswith("|") or len(cols)!=6: continue
        area,who,action,level,place,reason=cols
        if area not in ("Разработка","Обучение","Видеолаборатория") or who not in ("Людочка","Светочка"): continue
        if area=="Видеолаборатория" and place!="Задача": place=""
        k=area+"/"+who
        ok=(action in ("Обычный","Вернуть") and level=="Высокий" or
            action=="Повысить" and level==("Pro" if who=="Людочка" else "Max"))
        if k in modes or not ok or not reason or place not in ("Чат","Задача"):
            modes[k]=None
        else: modes[k]=dict(action=action,level=level,place=place,reason=plain(reason,190))
    return modes

def enrich_event(item,role,doc,study):
    code=item["id"]
    header=r"^#\s+"+(r"(?:ENOT-VIDEO-ACK\s+)?" if study=="video" and role=="ACK" else "")
    if not re.match(header+re.escape(code)+r"(?=\s|$)",doc.strip()): return
    rec=item[role]
    if study is True and role=="ASK":
        rec["lesson"]=lesson(doc.strip().splitlines()[0],code)
        messages=re.search(r"\b(\d+) сообщени\w* и (\d+) PNG\b",doc)
        if messages:rec["scope"]=[int(x) for x in messages.groups()]
    if not rec.get("brief"): rec["brief"]=for_owner(doc)
    if re.search(r"(?im)^\s*(?:\*\*)?Для Навигатора\s*—\s*требуется сверка режима",doc):
        rec["verifyMode"]=True

SYLLABUS="учебная-база/README.md"

def lesson_topics(doc,question):
    names={}
    for m in re.finditer(r"(?m)^\|\s*\[([0-9.]+)\]\(уроки/\1\.md\)\s*\|\s*([^|]+)\|",doc):
        title=plain(m[2],120).removeprefix(m[1]).strip()
        names[m[1]]=title.split(" - ",1)[-1]
    codes=dict.fromkeys(re.findall(r"учебная-база/уроки/([0-9.]+)\.md",question))
    return plain(" · ".join(dict.fromkeys(names[c] for c in codes if c in names)),155)
