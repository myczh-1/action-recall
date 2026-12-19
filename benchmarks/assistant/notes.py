from analyze import *
def notes(start,end):
 for r in sorted(collect(),key=lambda x:(x['i'],x['arm'])):
  if start<=r['i']<end:print(r['i'],r['arm'],r['summary'])
if __name__=='__main__':notes(int(sys.argv[1]),int(sys.argv[2]))
