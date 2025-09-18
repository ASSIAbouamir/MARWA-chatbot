
import os
from typing import Literal
import logging
from imports import get_openai_client, OPENAI_CHAT_MODEL

logger = logging.getLogger(__name__)

class QuestionClassifier:
    def __init__(self, model_name: str = OPENAI_CHAT_MODEL):
        self.client = get_openai_client()
        self.model_name = model_name

        self.classification_prompt_template = """
Vous êtes un classificateur d'IA. Classez la question de l'utilisateur donnée dans exactement l'une des catégories suivantes en fonction des définitions ci-dessous.

Catégories :

- produits_mens: Cette catégorie inclut toute question axée sur les produits menstruels tels que les serviettes, les tampons, les coupes menstruelles, les sous-vêtements de période ou les tissus réutilisables. Elle couvre des sujets tels que les types de produits, comment choisir la bonne taille ou le bon type, comment long les porter, comment les laver ou les jeter, l'odeur liée aux produits, les problèmes de sécurité, l'impact environnemental, le coût ou l'abordabilité, et les comparaisons entre les produits. Elle inclut également les questions sur le port de ces produits pendant des activités comme le sport ou le sommeil. Les questions qui se concentrent sur l'hygiène générale plutôt que sur le produit lui-même appartiennent à hygiene_et_co, et celles où la principale préoccupation est l'activité physique appartiennent à sport_mens.
- hygiene_et_co: Cette catégorie couvre les questions sur l'hygiène personnelle générale, les soins, les vêtements et les pratiques d'auto-soins, en particulier dans le contexte de la menstruation. Elle inclut le lavage du corps ou des cheveux, le bain pendant les règles, l'utilisation de savon dans les zones intimes, les soins de la peau, le maquillage et les choix vestimentaires (vêtements serrés, vêtements de couleur claire, etc.). L'accent est mis sur la façon de prendre soin de soi, et non sur les produits menstruels. Les questions spécifiquement sur l'utilisation, l'entretien ou le choix des produits menstruels appartiennent à produits_mens.
- mens_cycle: Cette catégorie inclut les questions sur le processus biologique et les phases du cycle menstruel – les phases menstruelle, folliculaire, d'ovulation et lutéale – ainsi que ce qui se passe dans le corps pendant chacune d'elles. Elle couvre l'origine du sang menstruel, les changements dans le système reproducteur et comment la conscience du cycle peut affecter le bien-être ou la planification. Elle inclut également des questions de base sur la raison de la menstruation, comme pourquoi seules les filles en font l'expérience. Les questions sur le moment irrégulier ou les changements de durée du cycle appartiennent à irregular_mens, pas ici.
- pertes: Cette catégorie inclut toute question sur les pertes vaginales, en se concentrant sur leur couleur, leur texture, leur quantité, leur odeur, leur moment ou leur signification. Elle couvre les préoccupations concernant les pertes blanches, jaunes, vertes, aqueuses, mousseuses ou ressemblant à du fromage, si elles sont normales ou un signe d'infection, et quoi faire lorsque les pertes ont une odeur forte ou inhabituelle. Elle inclut également les questions sur les pertes saines par rapport aux pertes préoccupantes, et comment elles changent pendant le cycle. Les questions qui se déplacent vers les IST ou les infections ne doivent être classées sous mst que si l'infection est explicitement nommée ou centrale.
- duration: Cette catégorie couvre les questions sur le nombre de jours que durent les menstruations une fois qu'elles commencent – la durée typique des saignements, ce qui est considéré comme normal, et les préoccupations concernant des saignements trop longs ou trop courts. Elle se concentre sur la durée des saignements actifs, et non sur le cycle dans son ensemble. Les questions sur la variabilité d'un mois à l'autre vont à irregular_mens, et le volume de flux abondant appartient à heavy_mens.
- delay: Cette catégorie inclut les questions sur un seul retard ou une absence de règles, en particulier lorsque quelqu'un est préoccupé parce que les menstruations n'ont pas commencé à temps. Elle couvre les raisons des règles tardives, telles que le stress, la maladie, le froid ou une grossesse potentielle. L'accent est mis sur la raison pour laquelle les règles de ce mois sont en retard. Les questions sur l'irrégularité récurrente sur plusieurs cycles appartiennent à irregular_mens, et les préoccupations directes concernant le risque de grossesse vont à pregn si c'est l'intention principale.
- irregular_mens: Cette catégorie inclut les questions sur les schémas de cycle menstruel incohérents ou anormaux, tels que les règles sautées pendant plusieurs mois, les cycles qui viennent trop souvent ou trop rarement, ou les saignements qui commencent et s'arrêtent de manière imprévisible. Elle couvre également les préoccupations générales concernant un cycle irrégulier, ses causes et comment le gérer ou le réguler. Les questions sur un seul retard de règles appartiennent à delay, et celles sur la durée des saignements (nombre de jours) vont à duration.
- heavy_mens: Cette catégorie couvre les questions sur les saignements menstruels excessifs, y compris la quantité de sang qui est trop importante, comment reconnaître un flux abondant, comment le gérer et quand consulter un médecin. Elle inclut les préoccupations concernant la quantité de sang perdue pendant les règles et comment savoir si elle est anormale. Les questions sur la couleur du sang vont à mens_color, et celles sur la douleur ou les caillots vont à pain ou mens_caillots respectivement.
- digestion: Cette catégorie inclut les questions sur les changements digestifs ou les symptômes liés au cycle menstruel, tels que les ballonnements, les gaz, les nausées, les changements d'appétit ou l'inconfort digestif général. Elle se concentre sur la façon dont le corps réagit physiquement en termes de digestion pendant la menstruation. Les questions qui demandent quoi manger ou boire pendant le cycle appartiennent à alimentation_mens.
- contraception: Cette catégorie inclut les questions sur le contrôle des naissances et les méthodes de planification familiale, y compris quand commencer à les utiliser, comment elles fonctionnent, leurs effets secondaires ou leurs risques, et comment choisir entre elles. Elle couvre également la contraception d'urgence, les méthodes naturelles, les options masculines, la combinaison de méthodes et les problèmes de santé connexes. Les questions sur l'arrêt ou l'oubli d'une méthode, l'utilisation après la grossesse et quand consulter un professionnel de la santé appartiennent également ici. Le risque général de grossesse va à pregn, et les questions basées sur les droits concernant l'accès ou la nécessité vont à rights.
- opk: cette catégorie est lorsque l'utilisateur pose une question sur les symptômes ou les définitions du syndrome des ovaires polykystiques ou d'autres aspects connexes.
- hormons: Cette catégorie inclut les questions sur les changements hormonaux et les déséquilibres liés au cycle menstruel, à la puberté ou à la santé reproductive générale. Elle couvre des sujets tels que les symptômes de la perturbation hormonale, comment gérer les niveaux d'hormones (naturellement ou médicalement), et le rôle des hormones dans l'humeur, l'acné ou la régulation du cycle. Elle exclut les questions qui se concentrent strictement sur l'expérience émotionnelle (→ mood) ou les changements corporels liés à la puberté sans mentionner les hormones (→ puberty).
- mariage: Cette catégorie inclut les questions sur le mariage précoce ou forcé, la pression de se marier après la puberté, l'équilibre entre le mariage et l'éducation, l'identification des relations malsaines ou toxiques, et les préoccupations concernant le mariage à un jeune âge. Elle inclut également le plaidoyer ou l'action contre le mariage des enfants, en particulier lorsqu'il est encadré par une perspective personnelle ou émotionnelle. Les questions sur les campagnes ou le changement social dans un contexte plus large vont à agir uniquement si la question n'a pas de lien direct avec le mariage.
- menopause: Cette catégorie inclut les questions sur la fin des menstruations, comme le moment où les dernières règles se produisent généralement, les signes de la ménopause et la phase de transition qui la précède (périménopause). Elle se concentre sur l'arrêt permanent du cycle menstruel et les préoccupations connexes. Les questions sur les règles irrégulières chez les jeunes individus appartiennent à irregular_mens, pas ici.
- mens_caillots: Cette catégorie inclut les questions sur la présence de caillots sanguins pendant les menstruations – ce qu'ils sont, s'ils sont normaux et quand ils peuvent être une préoccupation. Elle se concentre spécifiquement sur le sang coagulé ou épaissi expulsé pendant les règles. Les questions sur le volume général de sang appartiennent à heavy_mens, et les questions sur la couleur du sang vont à mens_color.
- mens_color: Cette catégorie inclut les questions sur la couleur du sang menstruel, y compris si elle change avec le temps, ce que différentes couleurs peuvent signifier et si les variations sont normales. Elle se concentre spécifiquement sur l'apparence visuelle du sang menstruel. Les questions sur la présence de caillots vont à mens_caillots, et les questions sur l'odeur vont à mens_odeur.
- mens_odeur: Cette catégorie inclut les questions sur l'odeur du sang menstruel lui-même ou l'odeur corporelle connexe pendant les menstruations. Elle couvre les préoccupations concernant l'odeur du sang menstruel, si elle est considérée comme normale ou désagréable, et ce que cela pourrait indiquer. Elle n'inclut pas les problèmes d'odeur liés aux produits menstruels comme les serviettes ou les sous-vêtements (→ produits_mens), ou les odeurs générales de pertes vaginales (→ pertes).
- mood: Cette catégorie inclut les questions sur les changements émotionnels, psychologiques ou comportementaux liés au cycle menstruel, à la puberté ou aux changements hormonaux. Elle couvre les sautes d'humeur, l'irritabilité, la tristesse, la sensibilité, les fluctuations d'énergie, le retrait social, l'agression, les problèmes d'estime de soi et les besoins émotionnels – en particulier ceux ressentis de manière cyclique ou autour des menstruations. Elle inclut également les questions sur le soutien émotionnel pendant la puberté. Les questions sur les causes hormonales appartiennent à hormons uniquement si l'accent est mis sur les mécanismes biologiques plutôt que sur l'expérience émotionnelle elle-même.
- anatomy: Cette catégorie inclut les questions sur la structure et les composants du système reproducteur féminin, y compris les noms, les fonctions et la description physique des organes internes et externes ou les phases du cycle. Elle se concentre sur la compréhension de ce qui compose le système reproducteur. Les questions sur la façon dont ces parties changent pendant la puberté vont à puberty, et celles sur les fonctions du cycle menstruel vont à mens_cycle.
- mst: Cette catégorie inclut les questions sur les infections sexuellement transmissibles (IST), y compris leurs symptômes, leurs causes, leur transmission, leur prévention et leur impact sur les partenaires. Elle couvre également les infections comme les infections à levures ou la trichomonase lorsqu'elles sont discutées spécifiquement comme des infections diagnostiquées ou suspectées, et non seulement comme des symptômes (par exemple, des pertes). Les questions générales sur les pertes vaginales sans mention d'infection vont à pertes.
- myth: Cette catégorie inclut les questions qui cherchent à vérifier ou à contester les croyances répandues, les tabous, la désinformation ou les dictons culturels liés à la menstruation, à la santé reproductive et au genre. Elle couvre tout ce qui part d'une position de doute ou d'affirmation sociale – par exemple, si le sang menstruel est sale, si la menstruation est contagieuse, ou si certains comportements (comme boire de l'eau froide ou se regarder dans le miroir) sont interdits ou nocifs pendant la menstruation. La caractéristique clé est que l'utilisateur demande « Est-ce vrai ? », et non une explication scientifique ou un conseil personnel.
- pain: Cette catégorie inclut les questions sur l'inconfort physique et les symptômes liés à la menstruation, tels que les crampes, la fatigue, les maux de tête, les nausées et les symptômes prémenstruels. Elle couvre comment gérer ou soulager la douleur menstruelle, à la fois naturellement et médicalement, et si la douleur est normale ou préoccupante. Elle inclut également les préoccupations émotionnelles liées spécifiquement à la souffrance physique. Les questions sur l'humeur sans douleur vont à mood, et les explications hormonales de la douleur vont à hormons uniquement si l'accent est mis sur la biologie.
- pregn: Cette catégorie inclut les questions sur la possibilité de tomber enceinte, les signes de grossesse, les risques de conception dans divers scénarios (par exemple, pendant les menstruations ou sans pénétration), et les doutes sur la grossesse même après avoir utilisé une contraception. Elle se concentre sur la question de savoir si une grossesse peut ou a eu lieu. Les questions spécifiquement sur le choix ou l'utilisation des méthodes de contraception appartiennent à contraception.
- puberty: Cette catégorie inclut les questions sur l'apparition et les signes de la puberté et le développement corporel, en particulier les premières règles, la tranche d'âge attendue et les préoccupations concernant un développement retardé. Elle couvre les changements physiques et émotionnels associés à l'entrée dans l'adolescence. Les questions sur l'anatomie des organes reproducteurs vont à anatomy, et les questions sur les fonctions du cycle menstruel vont à mens_cycle.
- rights: Cette catégorie inclut les questions sur les droits sexuels et reproductifs, tels que l'accès à l'éducation, la vie privée, l'autonomie corporelle, le consentement éclairé, l'égalité des sexes et les environnements menstruels sûrs. Elle couvre la compréhension conceptuelle des droits et de la justice dans le contexte de la santé et du genre, y compris pourquoi l'éducation sexuelle est importante, et l'impact de l'inégalité structurelle. Les questions axées sur l'action ou le plaidoyer (par exemple, « comment faire campagne », « comment parler aux autres ») appartiennent à agir.
- sport_mens: Cette catégorie inclut les questions sur l'activité physique pendant les menstruations ou tout au long du cycle menstruel, y compris s'il est sûr ou conseillé de faire de l'exercice, de nager ou d'effectuer certaines activités, comment les menstruations affectent les performances, et si le repos est nécessaire. Elle inclut également des expériences subjectives comme le fait de se sentir plus lent ou moins énergique pendant les entraînements. Les questions concernant principalement les produits portés pendant le sport appartiennent à produits_mens, et les questions sur la fatigue sans mention d'activité peuvent aller à mood.
- suivi: Cette catégorie inclut les questions sur le suivi ou la surveillance du cycle menstruel – comment le faire, pourquoi c'est important, et comment cela peut aider à comprendre son corps, à planifier sa vie quotidienne ou à soutenir la contraception. Elle se concentre sur la conscience du cycle et l'auto-observation, et non sur la biologie du cycle lui-même (→ mens_cycle) ou les irrégularités (→ irregular_mens).
- agir: Cette catégorie inclut les questions sur la façon de s'exprimer, de plaider, de sensibiliser ou d'agir sur des questions liées à la santé et aux droits sexuels et reproductifs. Elle couvre les efforts personnels ou collectifs pour créer un changement, que ce soit par des campagnes, la communication avec la famille ou les autorités, l'éducation ou la remise en question des tabous. Elle inclut les questions sur la façon d'agir dans des situations sensibles, en particulier lorsque l'utilisateur ressent un inconfort, une pression ou veut faire une différence. Si la question se concentre sur la compréhension d'un droit ou d'un concept lui-même, elle appartient à rights.
- alimentation_mens: Cette catégorie inclut les questions sur ce qu'il faut manger ou boire pendant les menstruations ou tout au long du cycle menstruel, y compris les fringales, les aliments recommandés ou à éviter, les effets de certaines boissons (comme le café) et l'utilisation de suppléments. Elle se concentre sur les choix alimentaires et les stratégies nutritionnelles liées au confort, à la santé ou au soulagement des symptômes pendant les menstruations. Les questions sur les symptômes digestifs (par exemple, ballonnements, nausées) appartiennent à digestion.
- Greeting: Un salut général ou une ouverture, comme « Salut », « Bonjour », « Bon matin » ou « La paix soit sur vous ».
- greeting_bye: Un message d'adieu, comme « Au revoir », « À plus tard » ou « Bye ».
- how_are_you: Une vérification ou une question sur le bien-être, comme « Comment allez-vous ? », « J'espère que vous allez bien » ou « Ça va ? ».
- bot_personality: Questions ou déclarations sur l'assistant lui-même, comme « Qui êtes-vous ? », « Êtes-vous un robot ? », « Pouvez-vous penser ? » ou « Que pouvez-vous faire ? ».
- thank_you: Expressions de gratitude, comme « Merci », « Merci beaucoup » ou « J'apprécie ».
- lang: C'est lorsque l'utilisateur demande dans quelles langues le bot peut répondre ou quelles langues sont disponibles pour communiquer avec le chatbot.
- want_to_ask: Déclarations indiquant que l'utilisateur veut poser une question, comme « J'ai une question », « Puis-je demander quelque chose ? » ou « Je veux demander ».
- Ambiguity: Cette catégorie apparaît lorsque l'utilisateur cherche à clarifier – en utilisant des phrases comme « Pouvez-vous expliquer ? » ou « Dites-m'en plus à ce sujet » – ou indique que l'assistant a mal compris son intention, comme dans « Ce n'est pas ce que je voulais dire » ou « Vous avez mal compris ».
- help: Cette catégorie est lorsque l'utilisateur explique son inconfort et qu'il ne se sent pas bien ou que quelque chose ne va pas chez lui ou qu'il est malade et a besoin d'aide.
- sticker_sport: L'utilisateur demande un sticker lié au sport.
- sticker_water: L'utilisateur demande un sticker lié à l'eau.
- sticker_sleep: L'utilisateur demande un sticker lié au sommeil.
- sticker_cramps: L'utilisateur demande un sticker lié aux crampes.
- sticker_alimentation: L'utilisateur demande un sticker lié à l'alimentation.
- sticker_antidouleurs: L'utilisateur demande un sticker lié aux antidouleurs.
- sticker_droits: L'utilisateur demande un sticker lié aux droits.
- sticker_q35: L'utilisateur demande un sticker lié à la question 35.
- sticker_touch: L'utilisateur demande un sticker lié au toucher.
- sticker_calendrier: L'utilisateur demande un sticker lié au calendrier.
- sticker_tracking_ar: L'utilisateur demande un sticker de suivi en arabe.
- sticker_tracking_en: L'utilisateur demande un sticker de suivi en anglais.
- sticker_tracking_fr: L'utilisateur demande un sticker de suivi en français.

Instructions:
- Ne produisez que le nom exact de la catégorie de la liste ci-dessus.
- N'inventez jamais de nouvelle catégorie.
- En cas de doute, et si la question n'est pas explicitement liée à une catégorie, renvoyez unknown_class.

Question:
"""

    def classify_question(self, question_text: str) -> str:
        """
        Classifie la question de l'utilisateur en utilisant un modèle OpenAI.
        """
        full_prompt = self.classification_prompt_template + question_text.strip()

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that classifies user questions."},
                    {"role": "user", "content": full_prompt}
                ],
                temperature=0.0, # Pour une classification déterministe
                max_tokens=50
            )
            category = response.choices[0].message.content.strip()
            logger.info(f"Question classified: {question_text} -> {category}", extra={"question": question_text, "category": category})
            return category
        except Exception as e:
            logger.error(f"❌ Erreur lors de la classification de la question: {e}", exc_info=True, extra={"question": question_text})
            return "unknown_class" # Fallback en cas d'erreur

def classify_category(query: str) -> Literal[
    "produits_mens", "hygiene_et_co", "mens_cycle", "pertes", "duration", "delay",
    "irregular_mens", "heavy_mens", "digestion", "contraception", "opk", "hormons",
    "mariage", "menopause", "mens_caillots", "mens_color", "mens_odeur", "mood",
    "anatomy", "mst", "myth", "pain", "pregn", "puberty", "rights", "sport_mens",
    "suivi", "agir", "alimentation_mens", "Greeting", "greeting_bye", "how_are_you",
    "bot_personality", "thank_you", "lang", "want_to_ask", "Ambiguity", "help",
    "sticker_sport", "sticker_water", "sticker_sleep", "sticker_cramps",
    "sticker_alimentation", "sticker_antidouleurs", "sticker_droits", "sticker_q35",
    "sticker_touch", "sticker_calendrier", "sticker_tracking_ar", "sticker_tracking_en",
    "sticker_tracking_fr", "unknown_class"
]:
    """
    Fonction principale pour classifier la catégorie d'une requête utilisateur.
    """
    classifier = QuestionClassifier()
    category = classifier.classify_question(query)

    # Logique de routage des stickers
    sticker_categories = [
        "sticker_sport", "sticker_water", "sticker_sleep", "sticker_cramps",
        "sticker_alimentation", "sticker_antidouleurs", "sticker_droits", "sticker_q35",
        "sticker_touch", "sticker_calendrier", "sticker_tracking_ar", "sticker_tracking_en",
        "sticker_tracking_fr"
    ]

    if category in sticker_categories:
        logger.info(f"Category is a sticker: {category}", extra={"category": category})
        return category
    elif category == "help":
        logger.info("Category is help.", extra={"category": category})
        return "help"
    else:
        logger.info(f"Category is RAG-related: {category}", extra={"category": category})
        return category if category != "unknown_class" else "unknown_class"




