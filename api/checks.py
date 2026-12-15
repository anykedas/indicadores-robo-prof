import re

def validate(code,kind,refs):
    src=re.sub(r'//[^\n]*|\{.*?\}|\(\*.*?\*\)|"(?:[^"]|"")*"',' ',code,flags=re.S).lower()
    errors=[]
    if not re.search(r'\bbegin\b',src) or not re.search(r'\bend\s*[;.]?\s*$',src):
        errors.append('Código incompleto. Confira begin e end.')
    if len(re.findall(r'\bbegin\b',src))!=len(re.findall(r'\bend\b',src)):
        errors.append('Quantidade de begin e end diferente.')
    if re.search(r'\bvar\b.*\binput\b',src,re.S): errors.append('input deve preceder var.')
    if kind=='Indicador' and re.search(r'\b(?:buy|sellshort|selltocover|buytocover)(?:atmarket|limit|stop)\b|\bcloseposition\b',src):
        errors.append('Comandos de execução em indicador.')
    names=set(re.findall(r'\b(\w+)\s*\(',src.split('begin')[0]))
    types={}
    for group,t in re.findall(r'([\w, \t]+)\s*:\s*(\w+)',src):
        for name in re.sub(r'^\s*var\s+', '',group).split(','):
            names.add(name.strip())
            types[name.strip()]=t
    for name,val in re.findall(r'\b(\w+)\s*:=\s*([^;\n]+)',src):
        if name not in names and name!='result': errors.append(f'Confira declaração de {name}.')
        if types.get(name) in ['float','integer'] and val.strip() in ['true','false']:
            errors.append(f'Tipo incompatível em {name}.')
    stack=[]
    for m in re.finditer(r'(\w+)?\s*\(|\)|,',src):
        token=m[0].strip()
        if token.endswith('('): stack.append([m[1],0,m.end()])
        elif token==',' and stack: stack[-1][1]+=1
        elif token==')':
            if not stack:
                errors.append('Parêntese extra.')
                continue
            name,n,start=stack.pop()
            if not name or name in names or name in 'if then else and or not while until for do to'.split(): continue
            if re.fullmatch(r'plot(?:[2-9]|[1-9]\d)',name) and 'plot' in refs: name='plot'
            if name not in refs:
                errors.append(f'Função não encontrada no manual: {name}.')
                continue
            sig=re.findall(r'(?:função|procedimento)\s+'+re.escape(name)+r'\(([^()]*)\)',refs[name],re.I)
            if len(sig)==1 and not re.search(r'[\[\]=|]|opcional',sig[0],re.I):
                count=sig[0].count(':')
                if count and count!=n+int(bool(src[start:m.start()].strip())):
                    errors.append(f'Confira parâmetros de {name} ({count} documentados).')
    if stack: errors.append('Parêntese aberto.')
    return list(dict.fromkeys(errors))[:20]
