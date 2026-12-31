"""Check relative links of the amended guide on a local checkout."""
from pathlib import Path
from collections import Counter
import re
root=Path(__file__).resolve().parent
stats=Counter()
for file in ['review.md','by-card.md','README.md']:
    body=(root/file).read_text()
    for title,url in re.findall(r'\[([^\]]+)\]\(([^)]+)\)',body):
        path,_,fragment=url.partition('#')
        dest=root/path
        if not dest.is_file():raise ValueError(url)
        if fragment:
            content=dest.read_text()
            if fragment.startswith('L'):
                number=int(fragment[1:])
                if not 1<=number<=len(content.splitlines()):raise ValueError(url)
                if title.startswith('№') and content.splitlines()[number-1].split('\t')[0]!=title[1:]:raise ValueError(title)
                if '/' in title and title.split('/')[1].isdigit() and number!=int(title.split('/')[1])+1:raise ValueError(title)
            elif content.count('<a id="'+fragment+'"></a>')!=1:raise ValueError(url)
        stats[file]+=1
    if stats[file]!=body.count(']('):raise ValueError(file)
print('resolved references',dict(stats),sum(stats.values()))
