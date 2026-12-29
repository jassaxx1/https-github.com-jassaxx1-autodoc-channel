"""Clay-cartoon Shorts: the organs tell the story themselves. 'who> line' = one shot. *WORD = highlighted caption."""
# voice id, speed, pitch (1 = as recorded)
CAST=dict(stomach=('am_puck',1.12,.97),gut=('af_bella',1.14,1.06),brain=('bm_george',1.16,1.05),bubble=('af_sky',1.05,1.42),heart=('am_fenrir',1.16,1.0),liver=('am_onyx',1.12,.96),
 muscle=('am_santa',1.16,.98),fat=('am_puck',1.05,.86),cell=('af_nicole',1.2,1.2),lung=('af_heart',1.14,1.06),kidney=('bf_emma',1.15,1.08),drop=('af_sky',1.1,1.25),skin=('af_sarah',1.15,1.05),protein=('am_echo',1.15,1.15),creatine=('am_echo',1.18,1.12))
EPS={}
def ep(k,s): EPS[k]=[l.strip().split('> ',1) for l in s.strip().splitlines() if l.strip()]
ep('cfizz','''
stomach> Ugh. *CHAMPAGNE. You know this stuff hits you *FASTER, right?
bubble> Wheee! We're the *BUBBLES! Make *ROOM!
stomach> They fill me up with *GAS. But me? I only take in a *LITTLE alcohol.
gut> That's *MY job, honey. I'm your small *INTESTINE. Most of it gets in through *ME.
stomach> So the bubbles may *PUSH it to you *SOONER.
gut> That's the leading *IDEA. Nobody has *PROVED it.
brain> But scientists did *TEST it! {Twelve|*12} people drank champagne. And the same champagne, gone *FLAT.
brain> With *BUBBLES? More alcohol in the *BLOOD. And much... *SLOWER... reactions.
brain> The head start *FADES in under an *HOUR. And some people don't get it at *ALL.
stomach> So do me a *FAVOR. Eat *FIRST. Food slows it *DOWN.
brain> And if you *DRINK... don't *DRIVE.
''')

ep('cplunge','''
heart> A polar *PLUNGE? On New Year's *DAY? Are you *KIDDING me?
lung> Second *ONE. The cold hits. And we... *GASP! You can't *STOP it. It's called cold *SHOCK.
lung> And if your head is *UNDER? That gasp can pull in *WATER.
heart> At about {thirty|*30} seconds, it *PEAKS. I'm *RACING over here!
heart> Your blood vessels *SQUEEZE. Blood moves *AWAY from your skin, to protect *US.
brain> In a few *MINUTES, the shock *FADES. But you're losing heat about {twenty five|*25} times *FASTER than in air.
brain> You climb *OUT. You feel *AMAZING. And your body keeps getting *COLDER!
brain> It's called *AFTERDROP. You can hit your coldest point *AFTER you're out.
lung> So go in *SLOWLY. And never *ALONE.
heart> Got a *HEART or *LUNG problem? Ask your *DOCTOR first.
heart> So... would you *DO it?
''')
ep('cwrap','''
brain> Your body just dropped its {twenty twenty six|*2026} *WRAPPED. And number one is *WILD!
heart> I beat about {thirty seven million|*37 *MILLION} times. Without one day *OFF.
heart> And I pumped around {three million|*3 *MILLION} liters of blood. More than an *OLYMPIC *POOL!
lung> We took more than {seven million|*7 *MILLION} *BREATHS. You're *WELCOME.
brain> You *BLINKED around {five million|*5 *MILLION} times. And you probably just did it *AGAIN.
cell> And number *ONE is... *ME! Red blood *CELLS!
cell> Your bones make over {two million|*2 *MILLION} of us... every *SECOND!
cell> That's about {seventy five trillion|*75 *TRILLION}. In one *YEAR!
brain> And we did all of that while you were *ASLEEP, *STRESSED, or on your *PHONE.
heart> So send this to someone whose *HEART you want beating in {twenty twenty seven|*2027}.
''')
ep('cbelly','''
fat> A *HUNDRED crunches a day? And I'm *STILL here!
muscle> Because you're training *ME! I'm the *MUSCLE. That's the *FAT. It just sits on *TOP.
brain> Scientists *TESTED it. {Six|*6} weeks of ab workouts. Belly fat? *NO *CHANGE.
muscle> I can't just *EAT the fat next door!
fat> I have to be broken *DOWN, and travel in your *BLOOD.
brain> So your body takes fat from *EVERYWHERE. *YOU don't get to *CHOOSE. And your *GENES decide a lot about where you *STORE it.
liver> There's a second kind too, *DEEPER. Around us *ORGANS. That's the *RISKY one.
muscle> The good *NEWS? Moving your whole *BODY can help *SHRINK it.
fat> And when I finally *LEAVE? Most of me goes out... in your *BREATH. *Byeee!
muscle> So keep the *CRUNCHES, for *ME. But for the *BELLY... get *MOVING!
''')
ep('ccrea','''
muscle> *CREATINE! Everybody's talking about it. So what does it *DO to me?
creatine> Hi! You already *MAKE me. About *HALF comes from your own body. The rest, from *MEAT and *FISH.
muscle> And about {ninety five percent|*95%} of it lives with *ME. In your *MUSCLES.
muscle> When you lift something *HEAVY, I burn a fuel called {A T P|*ATP}. And it runs *LOW in *SECONDS!
creatine> I help *REFILL it! So you may get one more *REP.
muscle> That extra *WORK is what builds me *UP. And no, creatine isn't a *STEROID.
creatine> The *SCALE going up? At first, some of that is *WATER. Pulled *INTO your muscles.
brain> *HAIR loss? Most of the evidence shows *NO link.
kidney> In *HEALTHY people, recommended amounts didn't cause us *DAMAGE. Kidney *PROBLEMS? Ask your *DOCTOR first.
creatine> So I'm not *MAGIC. I'm a spare *BATTERY. You still have to *LIFT!
''')
ep('cprot','''
protein> I'm the *PROTEIN shake you just drank! Where am I *GOING?
stomach> To *ME! My acid and enzymes cut you into *PIECES.
gut> Then I turn you into tiny *AMINO acids. And slip you into the *BLOOD.
muscle> Ooh, *DELIVERY! I'll take some, to *REPAIR and *GROW.
brain> Hey! Your *HAIR, your *SKIN, and your *ORGANS need some too!
liver> Too *MUCH? Your body can't *STORE extra amino acids. So I strip off the *NITROGEN.
kidney> And we flush it out... as *PEE.
fat> What's *LEFT? It gets burned for *ENERGY. Or stored... as *ME!
muscle> So more *PROTEIN doesn't mean more *MUSCLE. The *WORKOUT is what tells me to *GROW.
kidney> Kidney *PROBLEMS? Talk to your *DOCTOR before a high protein diet.
''')
ep('cwalk','''
heart> What if you *WALKED for {ten|*10} minutes, right after you *EAT?
stomach> You just finished your *MEAL. And *SUGAR starts pouring into your *BLOOD.
cell> If you *SIT, it climbs *HIGHER! And your body needs *INSULIN to clear it.
muscle> So stand *UP! And *WALK!
muscle> Your leg muscles wake *UP. That's *ME! And I start pulling *SUGAR out of your blood, for *FUEL.
brain> Scientists *TESTED it. {Twelve|*12} people drank a *SUGAR drink. {Ten|*10} minutes of walking, right *AWAY, made the peak *LOWER.
brain> They tried {thirty|*30} minutes too. But starting *LATER. That time, the peak didn't clearly *DROP.
heart> So *TIMING matters. Start right *AWAY, before the sugar *PEAKS.
muscle> And the pace was *EASY. No *GYM. No *RUNNING.
stomach> So tonight, after *DINNER... who are you *WALKING with?
''')
ep('csore','''
muscle> Ow! *OW! Why do I hurt *MORE two days *LATER?
brain> You *LIFTED. You felt *FINE. Maybe even *STRONG.
muscle> But my *FIBERS picked up tiny bits of *DAMAGE.
muscle> Mostly when you *LOWER the weight. I'm *STRETCHING, while I'm still *PULLING!
brain> And no, it's not lactic *ACID. That's back to normal in about an *HOUR.
muscle> So why the *DELAY?
brain> Nobody's fully *SURE. The leading idea? *INFLAMMATION, slowly building *UP.
muscle> It *PEAKS one to three days *AFTER. Hello, *STAIRS.
brain> But here's the *GOOD part. Muscles *ADAPT. The *SAME workout hurts *LESS next time.
muscle> Easy *MOVEMENT may help. So go *LIGHT, not *ZERO.
kidney> Really severe *PAIN, or dark *BROWN pee? That's not normal *SORENESS. Get medical *HELP!
''')
BPM=dict(cfizz=120)
def _fizz(h):
    S,put,r=h['S'],h['put'],h['rng']
    for a,b,n,v in((S[1],S[3],34,.16),(S[4],S[5],22,.18),(0,S[1],8,.10)):
        for q in r.uniform(a,b,n): put(q,h['bub'](),v)
    put(S[1]+.02,h['boom'](),.35); put(S[2]+.05,h['boing'](120,.6),.3)
    for i in range(12): put(S[6]+1.3+i*.06,h['pop'](),.22)
    put(S[7]+.7,h['boing'](330,.7),.22); put(S[9]+1.75,h['bub'](),.5); put(S[9]+1.9,h['ding'](),.15); put(S[10]+.65,h['boom'](),.45)
SFX=dict(cfizz=_fizz)
