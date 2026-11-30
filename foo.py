f = {}
def setflag(flag, value):
    f[flag] = value

setflag('foo', 0)
def foo():
    if not f['foo']: print('fizz')
    return setflag('foo', 'bar')

print(foo(),f['foo'])