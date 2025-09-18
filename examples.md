# Exemples d'utilisation du Chatbot Marwa

Ce document fournit des exemples d'interactions avec le chatbot Marwa dans différentes langues (arabe, anglais, français) pour illustrer ses capacités RAG (Retrieval Augmented Generation) et de classification.

## Comment interagir avec le Chatbot

Le chatbot Marwa est conçu pour répondre à des questions sur la menstruation, la puberté et la santé sexuelle. Il utilise un système de classification pour router les requêtes vers la logique appropriée (RAG, stickers, aide, etc.) et un pipeline RAG pour générer des réponses informatives basées sur un corpus de documents.

Pour interagir, vous pouvez envoyer des messages texte ou audio (via l'API WhatsApp).

## Exemples en Français (FR)

### Question RAG (Récupération d'informations)

**Requête utilisateur:** "Quels sont les symptômes du syndrome des ovaires polykystiques ?"

**Réponse attendue (exemple):**

Le syndrome des ovaires polykystiques (SOPK) est une affection hormonale courante chez les femmes en âge de procréer. Les symptômes peuvent varier, mais incluent souvent des règles irrégulières ou absentes, un excès d'androgènes (hormones mâles) pouvant entraîner de l'acné, une pilosité excessive (hirsutisme) et/ou une perte de cheveux de type masculin, et des ovaires polykystiques (visibles à l'échographie). D'autres symptômes peuvent inclure une prise de poids, des difficultés à concevoir et une résistance à l'insuline. [source: doc_id:SOPK_FR:1-5]

### Question de Classification (Sticker)

**Requête utilisateur:** "Je veux un sticker sur le sport."

**Réponse attendue:** Envoi d'un sticker lié au sport.

### Question de Classification (Aide)

**Requête utilisateur:** "J'ai besoin d'aide."

**Réponse attendue:** Envoi d'un template d'aide.

### Salutation

**Requête utilisateur:** "Bonjour Marwa !"

**Réponse attendue:** Message d'introduction du chatbot.

## Exemples en Anglais (EN)

### RAG Question (Information Retrieval)

**User Query:** "What are the common symptoms of PMS?"

**Expected Response (example):**

Premenstrual Syndrome (PMS) refers to a group of physical and emotional symptoms that occur in the one to two weeks before a woman's period. Common symptoms include mood swings, irritability, anxiety, depression, fatigue, bloating, breast tenderness, headaches, and food cravings. The severity and type of symptoms can vary widely among individuals. [source: doc_id:PMS_EN:1-3]

### Classification Question (Sticker)

**User Query:** "Send me a sticker about cramps."

**Expected Response:** Sending a sticker related to cramps.

### Classification Question (Help)

**User Query:** "I need help."

**Expected Response:** Sending a help template.

### Greeting

**User Query:** "Hi Marwa!"

**Expected Response:** Chatbot introduction message.

## Exemples en Arabe (AR)

### سؤال RAG (استرجاع المعلومات)

**استعلام المستخدم:** "ما هي علامات البلوغ عند الفتيات؟"

**الرد المتوقع (مثال):**

البلوغ عند الفتيات هو عملية طبيعية تحدث عادة بين سن 8 و 13 عامًا، وتشمل تغيرات جسدية وهرمونية. من العلامات الشائعة ظهور براعم الثدي، نمو شعر العانة والإبطين، تسارع النمو، وتغيرات في شكل الجسم. تبدأ الدورة الشهرية عادة بعد حوالي سنتين إلى ثلاث سنوات من ظهور أولى علامات البلوغ. [source: doc_id:Puberty_AR:1-4]

### سؤال تصنيف (ملصق)

**استعلام المستخدم:** "أريد ملصق عن التغذية."

**الرد المتوقع:** إرسال ملصق متعلق بالتغذية.

### سؤال تصنيف (مساعدة)

**استعلام المستخدم:** "أحتاج مساعدة."

**الرد المتوقع:** إرسال قالب المساعدة.

### تحية

**استعلام المستخدم:** "مرحبا مروة!"

**الرد المتوقع:** رسالة تعريفية من الشات بوت.



