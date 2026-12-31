"""Words that say a claim is false, doubtful or a conspiracy theory, in the main languages we collect.

A transparent rule: when a headline is labelled by a cue, the page can show which word did it.
Stems, not whole words, so inflected forms match. Not claim-specific.
"""
import re

LATIN = r"""
fake|hoax|falsehood|false(?!\s+alarm)|untrue|debunk|bust(?:s|ed|ing)?\s+myth|myth\s+bust|myth|misinformation|disinformation|baseless|
unfounded|conspirac|rubbish|nonsense|bogus|dispel|den(?:y|ies|ied)\b|dismiss|rubbish|refute|misleading|mislead|pants on fire|not\s+(?:real|true|linked|cause)|
no\s+(?:evidence|link|explosion|sign)|didn.?t\s+(?:happen|cause)|did\s+not\s+(?:happen|cause)|never\s+happened|that\s+wasn.?t|won.?t\s+have|
does(?:n.?t|\s+not)|do(?:n.?t|\s+not)\s+have|has\s+no\b|no,|fact.?check|(?:ai|computer|digitally).{0,3}(?:generated|created|made)|deepfake|\bai\s+(?:image|photo|picture|hoax)|
generated\s+by\s+(?:ai|artificial)|(?:cread|gener|génér|créé|erzeug|erstell)\w*\s+(?:\w+\s+){0,2}(?:ia|ai|ki)\b|wild\s+(?:theory|claim)|deplorable|
fals[aoe]s?\b|falso|bulo|enga[nñ]os|desmient|mentira|conspir|teor[ií]a\s+de\s+la|inteligencia\s+artificial|inteligência\s+artificial|
farsa|desinform|boato|desment|montagem|
faux|fausse|infox|intox|d[ée]ment|complot|n.est\s+pas|n.a\s+pas|intelligence\s+artificielle|
falsch|gefälscht|gefaelscht|f[äa]lsch|verschw[öo]r|widerleg|dementi|k[üu]nstliche[rn]?\s+intelligenz|ki-(?:bild|foto|gener)|falschmeldung|
bufala|bufale|smenti|complott|intelligenza\s+artificiale|fotomontaggio|
nep\b|nepnieuws|nepfoto|verzonnen|onzin|ontkracht|
fałsz|fejk|nieprawd|spisk|zdement|sztuczn\w+\s+inteligen|
falešn|dezinform|konspir|neprav|falošn|podvod|vyvrát|um[eě]l\w+\s+inteligenc|umel\w+\s+inteligenc|
lažn|dezinf|zavjer|zaver|vešta[čc]k|umjetn|glupost|nema\s+znakova|
hamis|álhír|kacsa|összeesk|mesterséges\s+intelligencia|semmi\s+nem|cáfol|
fals[ăe]?\b|conspira[țt]|dezmin[țt]|fars[ăa]|inteligen[țt][ăa]\s+artificial|
sahte|yalan|uydurma|asılsız|yapay\s+zek|komplo|
palsu|hoaks|bohong|tin\s+giả|giả\s+mạo|sai\s+sự\s+thật|thuyết\s+âm\s+mưu|
falsk|konspirat|påhitt|l[øo]gn|kunstig\s+intelligens|väären|huijaus|tekoäly
"""
OTHER = r"""
фейк|фальш|ложн|опроверг|опровер|спросту|не\s+подтверд|не\s+нашли|не\s+было|не\s+підтверд|конспир|заговор|змов|фальсиф|якобы|нібито|
(?:искусственн\w+|штучн\w+)\s+(?:интеллект|інтелект)|нейросет|(?:генер|згенер|сгенер|созда|створ)\w*\s+(?:\w+\s+){0,2}(?:ии|ші)\b|(?:ии|ші)[- ](?:генер|фото)|лажн|вештачк|изкуствен|фалшив|дезинформ|теори\w*\s+на\s+заговор|теори\w*\s+завере|чушь|выдум|
ψε[υύ]δ|ψε[υύ]τικ|πλαστ|συνωμοσ|τεχνητ|από\s+τν|δεν\s+(?:έγινε|συνέβη)|ανυπόστατ|διαψε[υύ]|
مزي[ّ]?ف|مفبرك|كاذب|زائف|تنفي|نفي|نظرية\s+المؤامرة|مؤامر|الذكاء\s+الاصطناعي|شائع|إشاع|جعلی|تکذیب|شایعه|دروغ|هوش\s+مصنوعی|توطئه|جعلي|جھوٹ|
פייק|מזויפ|מזויף|שקר|קונספירצי|בינה\s+מלאכותית|
फर्जी|फ़र्ज़ी|फेक|झूठ|अफवाह|अफ़वाह|भ्रामक|গুজব|ভুয়া|মিথ্যা|போலி|வதந்தி|నకిలీ|ఫేక్|ปลอม|เท็จ|ข่าวลวง|ทฤษฎีสมคบคิด|
假|谣|謠|辟谣|闢謠|阴谋|陰謀|不实|不實|虚假|虛假|没有科学依据|並未|并未|否认|否認|澄清|ai\s*(?:图|圖|生成|合成|制作|製)|人工智能|没听到|什么都没|
偽|誤情報|デマ|フェイク|陰謀論|虚偽|ai生成|否定|
가짜|허위|음모론|사실\s*무근|루머|괴담|생성\s*ai|ai\s*(?:가|생성|사진)|조작
"""


def _join(block: str) -> str:
    return "|".join(p for line in block.split("\n") for p in line.strip().split("|") if p)


# Latin stems must start a word; other scripts have no reliable word boundary.
CUE = re.compile(rf"(?<![^\W_])(?:{_join(LATIN)})|{_join(OTHER)}", re.IGNORECASE)


def debunk_cue(text: str) -> str | None:
    m = CUE.search(text or "")
    return m[0].strip() if m else None
