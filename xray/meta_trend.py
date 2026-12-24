import json,pathlib,sys
sys.path.insert(0,'/tmp/x')
import meta_xmas as m
C,CI=m.C,m.CI
W='https://en.wikipedia.org/wiki/'
m.M={
'norovirus':('tnoro',"What the Winter Vomiting Bug Does Inside You #Shorts","Norovirus needs just a few virus particles to make you sick. Here's what it does inside you, why your gut runs backwards, and why soap and water beats hand sanitizer on this one."," If you can't keep fluids down, or notice signs of dehydration such as dizziness or hardly peeing, contact a doctor.",["https://www.cdc.gov/norovirus/about/index.html","https://www.cdc.gov/norovirus/causes/index.html","https://www.cdc.gov/norovirus/prevention/",W+"Norovirus",W+"Vomiting"],"#norovirus #stomachbug #humanbody",["norovirus","winter vomiting bug","stomach bug","stomach flu","why do we vomit","how norovirus spreads","hand sanitizer norovirus","human body","3d anatomy","mebodyo"]),
'flu-day-by-day':('tflu',"The Flu, Day by Day, Inside Your Body #Shorts","You feel fine, but the flu is already inside you. Here's what happens from day 0 to day 7. Timings are typical and vary from person to person."," Trouble breathing, chest pain, or symptoms that improve and then come back worse? Get medical help right away.",["https://www.cdc.gov/flu/signs-symptoms/index.html","https://www.cdc.gov/flu/hcp/clinical-signs/","https://www.upmc.com/healthbeat/respiratory-illness/stages-of-the-flu",W+"Influenza",W+"Fever","https://today.uconn.edu/2018/02/flu-body-makes-feel-awful"],"#flu #fluseason #humanbody",["flu","flu day by day","flu symptoms","flu stages","how long does the flu last","why do you shiver with a fever","body aches flu","human body","3d anatomy","mebodyo"]),
'swallowed-hair':('thair',"What Happens If You Swallow a Hair? #Shorts","You just swallowed a hair. Your stomach acid can't break it down, so here's where it goes. One hair is usually harmless; Rapunzel syndrome is extremely rare."," If someone often eats hair, a doctor can help.",[W+"Keratin","https://rosetta.to/u/scishow/what-happens-when-you-swallow-hair",W+"Rapunzel_syndrome","https://my.clevelandclinic.org/health/diseases/rapunzel-syndrome",m.SMALL,m.MAYO],"#hair #digestion #humanbody",["swallowed a hair","what happens if you swallow hair","hair in food","rapunzel syndrome","hairball","keratin","digestion","human body","3d anatomy","mebodyo"]),
'eyebrows':('tbrow',"Why Do You Even Have Eyebrows? #Shorts","Erase the eyes or erase the eyebrows: which face is harder to recognize? In a 2003 study of celebrity photos, it was the one with no eyebrows. The bone-ridge idea is one theory, not settled science.","",["https://journals.sagepub.com/doi/10.1068/p5027","https://www.healthline.com/health/why-do-we-have-eyebrows",W+"Eyebrow","https://www.york.ac.uk/news-and-events/news/2018/research/research-to-raise-a-few-eyebrows/"],"#eyebrows #face #humanbody",["eyebrows","why do we have eyebrows","what are eyebrows for","face recognition","eyebrow flash","human evolution","brow ridge","human body","3d anatomy","mebodyo"]),
}
def ts(x,c=','): return '%02d:%02d:%02d%s%03d'%(x//3600,x%3600//60,x%60,c,round(x%1*1000)%1000)
if __name__=='__main__':
    for k,(ep,t,d,x,s,h,tags) in m.M.items():
        T=json.load(open(f'/tmp/x/t_{ep}.json')); long=T.get('long'); kind='long' if long else 'short'
        p=pathlib.Path('/tmp/x/ready')/k; p.mkdir(parents=True,exist_ok=True); info='General info, not medical advice.'+x
        ch='\n\nChapters:\n'+'\n'.join('%d:%02d %s'%(a//60,a%60,n) for a,n in T['chapters']) if long else ''
        m=dict(kind=kind,title=t,description=d+ch+'\n\n'+info+'\n\nSources:\n'+'\n'.join(s)+'\n'+C+'\n\n'+h,tags=tags,video=k+'.mp4',thumbnail='thumb.jpg' if long else '',srt='captions.srt' if long else 'none.srt')
        if not long: m['instagram']=True; m['captions']={'instagram':d+'\n\n'+info+'\n\n'+CI}
        json.dump(m,open(p/f'{kind}_meta.json','w'),indent=1,ensure_ascii=False)
        if long:
            G=[g for S in T['scenes'] for g in S['words']]
            open(p/'captions.srt','w').write('\n'.join(f"{i+1}\n{ts(g['a'])} --> {ts(g['b'])}\n{' '.join(g['words']).replace('*','')}\n" for i,g in enumerate(G)))
        assert len(t)<=100 and len(m['description'])<4900,k
