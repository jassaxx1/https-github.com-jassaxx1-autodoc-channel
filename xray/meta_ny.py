import sys; sys.path.insert(0,'/tmp/x')
import meta_trend as mt, meta2 as m
W='https://en.wikipedia.org/wiki/'
m.M={
'body-2026-wrapped':('nwrap',"Your Body's 2026 Wrapped (Number 1 Is Wild) #Shorts","Your body made its own 2026 recap: about 37 million heartbeats, more than 7 million breaths, around 5 million blinks. Number one never stops. These are rough figures for a typical adult; yours will differ.","",["https://www.livescience.com/health/heart-circulation/how-many-times-does-a-heart-beat-in-a-day-what-about-in-a-lifetime","https://health.clevelandclinic.org/facts-about-the-heart",W+"Olympic-size_swimming_pool","https://www.lung.ca/lung-health/lung-info/breathing","https://my.clevelandclinic.org/health/body/blinking",W+"Red_blood_cell"],"#2026wrapped #newyear #humanbody",["2026 wrapped","body wrapped","year in review","how many times does your heart beat","heartbeats in a year","red blood cells","human body facts","human body","3d anatomy","mebodyo"]),
'champagne-hits-faster':('nfizz',"Why Does Champagne Hit You Faster? #Shorts","Same alcohol, but the bubbles may get it into your blood sooner. In a small study of 12 people, champagne with bubbles beat the same champagne gone flat. Why it happens isn't proven yet, and not everyone gets the effect."," If you drink, don't drive.",["https://pubmed.ncbi.nlm.nih.gov/12814909/","https://www.npr.org/sections/thesalt/2013/12/31/258588280/does-champagne-actually-get-you-drunker"],"#champagne #newyearseve #humanbody",["champagne","why does champagne hit faster","does champagne get you drunk faster","bubbles alcohol","new years eve","alcohol and your body","stomach","human body","3d anatomy","mebodyo"]),
'polar-plunge':('nplunge',"What a Polar Plunge Does to Your Body #Shorts","Would you jump into icy water on New Year's Day? Here's what happens from the first second, and why you can keep getting colder after you climb out."," Cold water can be dangerous. If you have a heart or lung condition, or take medicine for your heart, ask your doctor first, and never go in alone.",["https://www.smithsonianmag.com/science-nature/excitement-with-a-little-dash-of-fear-polar-plunges-ring-in-the-new-year-with-a-splash-but-what-actually-happens-to-your-body-180987934/",W+"Cold_shock_response","https://pmc.ncbi.nlm.nih.gov/articles/PMC4580772"],"#polarplunge #newyearsday #humanbody",["polar plunge","cold plunge","ice bath","cold shock","afterdrop","new years day","cold water swimming","human body","3d anatomy","mebodyo"]),
'belly-fat':('nbelly',"Why Is Belly Fat So Hard to Lose? #Shorts","A hundred crunches a day, and the belly is still there? In one study, six weeks of ab exercises alone didn't reduce belly fat. Here's where the fat really goes. (A few small trials did find a slight local effect.)"," Worried about your weight? A doctor can help.",["https://www.healthline.com/nutrition/do-ab-exercises-burn-belly-fat","https://www.sciencefocus.com/the-human-body/6-lessons-belly-fat-how-to-lose-it","https://pmc.ncbi.nlm.nih.gov/articles/PMC10680576","https://pmc.ncbi.nlm.nih.gov/articles/PMC3568069","https://www.npr.org/sections/health-shots/2014/12/16/371210831/when-you-burn-off-that-fat-where-does-it-go"],"#bellyfat #newyearsresolution #humanbody",["belly fat","why is belly fat so hard to lose","do crunches burn belly fat","visceral fat","spot reduction","where does fat go","new year resolution","human body","3d anatomy","mebodyo"]),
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
