"""Simple next-day forecasters. Inputs are previous observed counts only."""
import numpy as np
METHODS=['last_week','mean7','mean14','median7','weighted7']
def forecast(counts,method):
 a=np.array(counts,dtype=float)
 if len(a)!=14 or np.any(a<0):raise ValueError('Expected exactly 14 nonnegative prior day counts')
 if method=='last_week':return float(a[-7])
 if method=='mean7':return float(a[-7:].mean())
 if method=='mean14':return float(a.mean())
 if method=='median7':return float(np.median(a[-7:]))
 if method=='weighted7':return float(np.average(a[-7:],weights=np.arange(1,8)))
 raise ValueError('Unknown forecast method')
