from volume import compute
t=1800000000000
g=[dict(symbol='DEMO',open_ms=t-60000*i,quote_volume=500 if i<=5 else 100) for i in range(1,11521)]
x=list(compute(g,t))
assert x[0][4]==5 and x[1][4]==2.333333 and x[2][4]==1.013889
assert list(compute(g+[g[0]],t))==x
assert list(compute(g+[dict(g[0],open_ms=t,quote_volume=99999999)],t))==x
assert list(compute(g[1:],t))[0][5]=='missing_minutes'
assert list(compute([dict(r,quote_volume=0) for r in g],t))[2][5]=='zero_base'
for bad in (dict(g[0],quote_volume=15),dict(g[0],quote_volume=-5),dict(g[0],open_ms=t-10)):
    try:list(compute(g+[bad],t))
    except ValueError:pass
    else:raise AssertionError('invalid input was accepted')
print('OK')
