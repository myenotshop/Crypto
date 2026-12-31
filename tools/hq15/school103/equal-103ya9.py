"""Reproduce the open instructor audit and render mark() with isolated UI controls."""
import hashlib,subprocess,sys,shutil,tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent

def verify(file,ref):
    if hashlib.sha256(file.read_bytes()).hexdigest()!=ref:
        raise ValueError(file.name)

def main(data,ref):
    with tempfile.TemporaryDirectory() as temp:
        dst=Path(temp)
        verify(ref/'try.py','61d7ea7b1f8204fc2c116895ab91a2d8b8e4961c577de4b32d4fbafdace9e55f')
        verify(ref/'review.js','23bf2c0d9f4698c387f259f4dedfaf65e2af3267f4ad43833c8eedcc43801fdb')
        verify(ref/'chart.js','b5bff364bf88c47aece7530eb1280107af392f34d620dfdaa244b5d3b079c77d')
        for name in ['try.py','review.js','chart.js']:
            shutil.copyfile(ref/name,dst/name)
        with (HERE/'equal-103ya9.patch').open('rb') as diff:
            subprocess.run(['patch','-p5','--fuzz=0','--batch'],cwd=dst,stdin=diff,check=True)
        verify(dst/'try.py','fa578683af2e5717233c790907f867c8ade3f83c8026b7a58e602247018fbf58')
        verify(dst/'review.js','8d9ecb6946d9eb3e0f93ffcd9a46950d8ad2ca20a90df9a0eb2d6328a211a759')
        # Only the pinned plain-text substitutions, no copying or building the user's app.
        s=(dst/'try.py').read_text()
        changes=s[s.index('    t=target.read_text()'):s.index('    page=dst/')]
        import ast
        # Read only the literal replacement strings. Do not run try.py.
        text=(dst/'chart.js').read_text()
        functions=ast.parse("if True:\n"+changes).body[0].body
        for stmt in functions:
            if not isinstance(stmt,ast.Expr) or not isinstance(stmt.value,ast.Call):
                continue
            fn=stmt.value
            if not isinstance(fn.func,ast.Name) or fn.func.id!='change':
                continue
            old=ast.literal_eval(fn.args[0])
            if text.count(old)!=1:
                raise ValueError('changed chart input')
            if old=='function mark(){':
                new=(dst/'review.js').read_text().split('if(typeof module')[0]+'\nfunction mark(){'
            else:
                new=ast.literal_eval(fn.args[1])
            text=text.replace(old,new)
        (dst/'chart.js').write_text(text)
        output=subprocess.check_output(['node',HERE/'equal-103ya9.cjs',data,ref,dst])
        if output!=(HERE/'equal-103ya9.tsv').read_bytes():
            raise ValueError('table mismatch')
        subprocess.run(['node',HERE/'equal-ui-103ya9.cjs',data,ref,dst],check=True)

if __name__=='__main__':
    main(*(Path(t).resolve() for t in sys.argv[1:]))
