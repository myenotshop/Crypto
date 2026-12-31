def patch(code):
    def change(old,new):
        nonlocal code
        if code.count(old)!=1:raise ValueError(old)
        code=code.replace(old,new)
    change('LAYOUT="L1-15pulse"','import evidence45\nLAYOUT="L1-21pulse-sec"')
    change('    result=sorted(selected)','    evidence45.fill(rows,selected)\n    result=sorted(selected)')
    change('    lookup={row[0]',"    page.append(evidence45.report(meta))\n    lookup={row[0]")
    change('    key=hashlib.sha256((LAYOUT+digest+src.name).encode()+srt).hexdigest()',"""    comparison,status=evidence45.voice(src,home,cache,digest,srt,cues,note,a)
    voice_key=hashlib.sha256(json.dumps([comparison,status,note],ensure_ascii=False).encode()).hexdigest()
    key=hashlib.sha256((LAYOUT+digest+src.name).encode()+srt+voice_key.encode()).hexdigest()""")
    change('        extract(src,v,indices,out,rows)',"""        if not evidence45.reuse(cache,out,src,digest,cues,indices,rows):
            extract(src,v,indices,out,rows)""")
    change('        dump(out/\'lesson.json\',meta)',"""        meta.update(layout=LAYOUT,source_name=src.name,coverage=evidence45.coverage(rows,indices,d),
                    comparison=comparison,voice_status=status,voice_key=voice_key)
        dump(out/'lesson.json',meta)""")
    return code
