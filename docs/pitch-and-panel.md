# CODShield AI — 5-minute pitch script + panel Q&A

Screen pe pehle se khula rakho: frontend (localhost:5173), README evaluation
section, aur ek terminal. Recording se pehle teeno sample ek baar click karke
check kar lo ki backend chal raha hai.

## Pitch (bolne wali lines, screen action ke saath)

**0:00 — Problem, ₹ me**
"India me COD abhi bhi bahut bada hai, lekin COD ka sabse bada kharcha hai
RTO — parcel customer tak gaya, accept nahi hua, wapas aa gaya. Merchant ne
forward aur return, dono shipping di, aur kamaya zero. Ek RTO matlab lagbhag
₹120 ka seedha loss, aur agar 1,000 orders me 300 RTO hue to ₹36,000 sirf
shipping me gaya. CODShield AI har COD order ko dispatch se pehle score
karta hai, taaki merchant pehle se decide kare — ship, verify, partial
prepaid, ya hold."

**0:45 — Live demo: messy Hinglish address**
[Address needs fixing sample click karo]
"Ye ek real jaisa address hai — 'bhaiya mandir ke paas wala ghar hai, chowk
se left lena, Nanded - 400001'. System ne landmark samajh liya, lekin score
45 aaya, call-verify. Kyun? Har point ki wajah dikh rahi hai — pincode
400001 Mumbai ka hai, Nanded ka nahi, +20. House number missing, +15. First
order aur ₹3,499 ki value, +10. Aur neeche ye bhi hai ki kya fix karne se
score kitna gir jayega. Matlab risky order reject nahi hota, repair hota hai."
[Regular customer sample click] "Regular customer — score 0, seedha ship."
[Repeat returns sample click] "Aur ye repeat-returns customer — score 82,
hold. Past me 3 RTO, phone number me ek digit kam, pincode mismatch,
address adhoora — sab wajah ke saath, koi cartoon fake data nahi."

**2:00 — Scoring explainability**
"Score ek black box nahi hai. Weights pehle se domain logic se set hain —
past RTO sabse strong signal hai, +25. Address aur phone problems fixable
signals hain. Merchant ko har order par pata hai score kyun itna hai, isliye
wo action par trust kar sakta hai. Address parsing ke liye Gemini use hota
hai jab API key ho, lekin rule-based fallback hamesha hai — Gemini down ho
to bhi system chalta hai, aur response batata hai kis layer ne jawab diya."

**3:00 — Evaluation numbers**
[Batch CSV tab dikhao, sample batch score karo]
"Merchant ek-ek order nahi dekhta — subah poori CSV daalta hai, system
batata hai kitne ship, kisko call, kisko prepaid link, aur kul kitne
rupaye RTO risk me hain. Dashboard tab me wahi summary hai."
[Evaluation panel dikhao]
"Data synthetic hai, aur main ispar honest hu — lekin generator circular
nahi hai. Label hidden customer traits se banta hai, scorer ke rules se
nahi, isliye evaluation ka matlab hai. 4-fold cross-validation me precision
53.7%, recall 34.6%, AUC 0.708. Sabse important number ye calibration hai —
ship band me asal RTO 26%, call-verify band me 48%, partial-prepaid band me
73%. Score badhta hai to RTO sach me badhta hai. Rupee simulation me, stated
assumptions ke saath, CODShield ship-all se per 1,000 orders ₹4,771 behtar
hai, aur flagged orders ko block karne se bahut behtar — kyunki blocking
genuine customers ka margin bhi phenk deta hai."

**4:00 — Razorpay angle**
"Partial prepaid is product ka dil hai. 60–79 score par hum pura advance
nahi mangte — max ₹99 ya order ka 10%, baaki COD. Fake order wala itna bhi
nahi dega, genuine customer ke liye ye chhota commitment hai. Ye payment
link Razorpay se jayega, webhook confirm karega, phir dispatch hoga.
Razorpay ke liye ye COD orders ko prepaid me convert karne ka naya surface
hai, merchant ke liye RTO loss kam."

**4:40 — Limitations + future**
"Limitations clear hain — data synthetic hai, real merchant data par pilot
chahiye, recall abhi modest hai kyunki hum genuine customer ko disturb
nahi karna chahte. Future me real data par ML model ko is baseline se
benchmark karunga, WhatsApp verification aur checkout par address
assistance add hoga. Dhanyavaad."

## Panel sawal — jawab apne shabdon me

**Weights kahan se aaye? Tune kiye?**
Domain logic se pehle set kiye — past behaviour sabse strong, isliye +25;
fixable problems beech me; weak signals chhote. Evaluation data par fit
nahi kiye, warna numbers jhoothe hote. Real data mile to weights ko
logistic regression se compare karke update karunga.

**ML model kyun nahi?**
ML benchmark kiya hai — logistic regression scratch se likha, same CV folds
par. Uska AUC 0.697 hai, rule scorer ka 0.708; same recall par ML ki
precision zyada hai (60.3% vs 53.7%). Isliye UI me dono dikhte hain: rule
score wajah ke saath decision ke liye, ML probability second opinion ke
liye. Real merchant data aane par gradient boosting isi benchmark me
aayega.

**Synthetic data par evaluation ka kya matlab?**
Circular nahi hai isliye matlab hai: label hidden segment/traits se banta
hai, scorer sirf observable signals dekhta hai, bilkul production jaisa
jahan RTO ki asal wajah kabhi puri dikhti nahi. Numbers signal ki taakat
dikhate hain, real-world accuracy ka daava nahi karta.

**Precision sirf 53.7%? Recall 34.6%?**
Flagged orders me aadhe se zyada sach me RTO hain, base rate 31.8% ke
against — ye lift hai. Recall jaan-bujh kar conservative hai: genuine
customer ko galat flag karna margin khota hai. Threshold merchant apne
margin ke hisaab se move kar sakta hai, sweep evaluation me hai.

**₹ simulation ke assumptions?**
Sab README me likhe hain — RTO ₹120, margin 25%, verify 50% RTO rokta hai,
prepaid 60% rokta hai aur 15% genuine abandon karte hain. Ye assumptions
hain, measured facts nahi; pilot me yahi numbers measure honge.

**Gemini down ho jaye to?**
Rule parser fallback hai, bina key ke bhi pura system chalta hai. Demo
abhi rules par hi chal raha hai agar key set nahi hai.

**Partial prepaid se customer bhaag nahi jayega?**
Kuch jayenge — simulation me 15% abandonment mana hai, phir bhi net
positive hai kyunki RTO loss bachta hai. Aur ask chhota hai, pura advance
nahi — yahi conversion ka point hai.

**Privacy / phone data?**
Score order ke time banta hai, phone sirf validity aur store ke apne
repeat-cancel history se match hota hai. Production me data merchant ke
paas rahega, retention policy ke saath.
