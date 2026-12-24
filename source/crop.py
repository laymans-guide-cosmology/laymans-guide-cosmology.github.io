import re,subprocess,sys,html
pdf=sys.argv[1]
figs={'1.1':18,'2.1.1':36,'5.2.1':66,'5.3.2':71,'5.5.1':79}
for num,pg in figs.items():
    x=subprocess.run(['pdftotext','-f',str(pg),'-l',str(pg),'-bbox-layout',pdf,'-'],capture_output=True,text=True).stdout
    blocks=[]
    for m in re.finditer(r'<block xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</block>',x,re.S):
        x0,y0,x1,y1=map(float,m.groups()[:4]);words=re.findall(r'>([^<]+)</word>',m.group(5))
        blocks.append((y0,y1,x0,x1,' '.join(words),m.group(5).count('<line')))
    cap=[b for b in blocks if b[4].startswith('Figure '+num)][0]
    prose=[b for b in blocks if b[1]<=cap[0]+1 and (b[3]-b[2])>330 and b[5]>=2 and not b[4].startswith('Figure')]
    top=max([b[1] for b in prose],default=40)
    print(num,pg,top,cap[0])
    print(f'{num} {pg} {top} {cap[0]}',file=open('/tmp/crops.txt','a'))
