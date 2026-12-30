"""Minimal lifetime reproducer, not the decoder. Zero-based feed then count++."""
def trial(n, links):
    live={}
    chosen_names={}
    for i in range(n):
        name=(0,i)
        live[i]=name
        if i in links:
            chosen_names[i]=name  # keep lightweight identities, no pixels
        live.pop((i+1)-4000,None)
    assert all(k in chosen_names for k in links)
    return [k for k in links if k not in live], [chosen_names[k] for k in links]

if __name__=="__main__":
    for n in (3999,4000,4001,102900):
        print(n,trial(n,{0,n-1})[0])
