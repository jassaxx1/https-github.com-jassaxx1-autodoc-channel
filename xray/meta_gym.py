import sys; sys.path.insert(0,'/tmp/x')
import meta_trend as mt, meta2 as m
W='https://en.wikipedia.org/wiki/'
m.M={
'what-creatine-does':('gcrea',"What Does Creatine Actually Do Inside You? #Shorts","Your body already makes creatine, and nearly all of it sits in your muscles. Here's what the powder really does, why the scale can go up, and what the evidence says about hair and kidneys."," Creatine isn't for everyone. If you have kidney or liver disease, diabetes or bipolar disorder, or you're pregnant or breastfeeding, talk to a doctor first.",["https://my.clevelandclinic.org/health/treatments/17674-creatine","https://pmc.ncbi.nlm.nih.gov/articles/PMC7871530","https://pressbooks.calstate.edu/nutritionandfitness/chapter/8-2-phosphagen-system-atp-cp-system/"],"#creatine #gym #humanbody",["creatine","what does creatine do","is creatine safe","creatine water weight","creatine hair loss","creatine kidneys","gym beginner","human body","3d anatomy","mebodyo"]),
'where-protein-goes':('gprot',"Where Does Your Protein Shake Actually Go? #Shorts","Follow a protein shake through your body: stomach, small intestine, blood, muscles. And here's what your body does when there's more than it needs."," If you have kidney disease, ask your doctor before eating a high protein diet.",["https://med.libretexts.org/Bookshelves/Nutrition/Science_Physiology_and_Nutrition_for_the_Nonscientist_(Morrill)/11%3A_Dietary_Protein/11.04%3A_Excess_Dietary_Protein","https://health.clevelandclinic.org/can-you-eat-too-much-protein","https://digfir-published.macmillanusa.com/pope1e/pope1e_ch8_7.html"],"#protein #gym #humanbody",["protein","protein shake","where does protein go","too much protein","amino acids","protein kidneys","gym beginner","human body","3d anatomy","mebodyo"]),
'walk-after-eating':('gwalk',"Walk for 10 Minutes Right After You Eat #Shorts","In a small 2025 study, 12 healthy young adults had a sugar drink. A 10-minute easy walk right away lowered their blood sugar peak; a 30-minute walk that started later didn't clearly lower it. A real meal may act differently. The curves show the idea, not exact numbers."," If you take medicine for diabetes, ask your doctor what's right for you.",["https://www.medicalnewstoday.com/amp/articles/even-a-2-minute-walk-after-a-meal-may-help-reduce-risk-of-type-2-diabetes","https://www.news-medical.net/news/20250703/Short-walks-after-meals-deliver-big-benefits-for-blood-glucose.aspx","https://doi.org/10.1038/s41598-025-07312-y"],"#walking #bloodsugar #humanbody",["walking after eating","walk after dinner","blood sugar spike","10 minute walk","how muscles use sugar","insulin","new year habits","human body","3d anatomy","mebodyo"]),
'first-workout-sore':('gsore',"Why Your First Workout Hurts 2 Days Later #Shorts","You felt fine at the gym. Two days later, the stairs hurt. Here's what's going on inside your muscles, and why the next time is easier."," Severe muscle pain, weakness, or dark, tea-colored pee after exercise can be rhabdomyolysis. Get medical help right away.",[W+"Delayed_onset_muscle_soreness","https://theconversation.com/health-check-why-do-my-muscles-ache-the-day-after-exercise-41820","https://www.cdc.gov/niosh/rhabdo/about/"],"#gym #musclesoreness #humanbody",["muscle soreness","doms","why do muscles hurt after workout","first day at the gym","lactic acid myth","sore after gym","gym beginner","human body","3d anatomy","mebodyo"]),
}
ts=mt.ts
import json,pathlib
C,CI=mt.C,mt.CI
if True:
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
