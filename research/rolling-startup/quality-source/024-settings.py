def settings(rate):
    n = 2*round(rate*.032)
    hop = round(rate*.016)
    edges = [float(v) for v in (0,80,160,315,630,1250,2500,5000,10000,20000) if v < rate/2]
    edges.append(float(np.nextafter(rate/2, np.inf)))
    return n, hop, edges