"""Evidence-led chapters for the bilingual first-year research game.
Public survey tables are explicitly published aggregates; public comments loaded at runtime.
No personal WhatsApp messages or names enter this module.
"""
from __future__ import annotations
import io
import math
from collections import Counter
from functools import lru_cache
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

PEW_SOURCE='https://www.pewresearch.org/religion/fact-sheet/public-opinion-on-abortion/'
PEW_INFO='Pew Research Center, Public Opinion on Abortion, 12 March 2026; survey Jan 20–26 2026 (United States).'
GOEMO_SOURCE='https://github.com/google-research/google-research/tree/master/goemotions'
GOEMO_DATA='https://raw.githubusercontent.com/google-research/google-research/master/goemotions/data/test.tsv'
GOEMO_LABELS='https://raw.githubusercontent.com/google-research/google-research/master/goemotions/data/emotions.txt'
ESS_SOURCE='https://ess.sikt.no/en/'
WVS_SOURCE='https://www.worldvaluessurvey.org/WVSContents.jsp?CMSID=Documentation'
ARTICLE='Berenika Dyczek (2025), „Analiza sentymentu w sytuacjach kryzysowych. Wykorzystanie AI do badania dynamiki komunikacji w grupach WhatsApp w czasie kryzysu”, w: Bad AI. Nauka w erze sztucznej inteligencji, Wydawnictwo Uniwersytetu Wrocławskiego, s. 141–166.'

PEW_HISTORY = pd.DataFrame([
    (2019,61,38),(2020,60,38),(2021,59,39),(2022,62,36),
    (2023,62,36),(2024,63,36),(2026,60,38)
],columns=['year','legal','illegal'])
PEW_AGE = pd.DataFrame([
    ('18–29',66,34),('30–49',61,38),('50–64',57,40),('65+',57,41)
],columns=['age','legal','illegal'])
PEW_GENDER = pd.DataFrame([
    ('Women',64,34),('Men',55,44)
],columns=['group','legal','illegal'])
ARTICLE_TEXTBLOB = {'Neutral':93.82, 'Positive':5.73, 'Negative':0.45}
ARTICLE_BERT = {'Very negative':38.8,'Negative':4.1,'Neutral':18.4,'Positive':17.6,'Very positive':21.1}

@st.cache_data(show_spinner=False, ttl=12*3600)
def get_public_goemotions():
    """Fetch only the official curated test split, and fail transparently offline."""
    import urllib.request
    with urllib.request.urlopen(GOEMO_DATA,timeout=12) as res:
        raw=res.read()
    with urllib.request.urlopen(GOEMO_LABELS,timeout=12) as res:
        names=res.read().decode('utf-8').splitlines()
    df=pd.read_csv(io.BytesIO(raw),sep='\t',header=None,names=['text','labels','id'],dtype=str,keep_default_na=False)
    df['label_list']=df['labels'].apply(lambda x:[int(z) for z in str(x).split(',') if z.strip().isdigit()])
    df['names']=df['label_list'].apply(lambda arr:[names[z] for z in arr if z<len(names)])
    if len(df)<5000 or len(names)<20:raise ValueError('Unexpected GoEmotions format')
    return df,names

def T(pl,en,is_pl):return pl if is_pl else en

def worked_example(polish, english, pl, label=('Pokaż przykładową odpowiedź', 'Show an example answer')):
    with st.expander(T(*label, pl)):
        st.markdown(T(polish, english, pl))


def two_columns_code(explanation_pl,explanation_en,code,pl):
    a,b=st.columns([1.13,1])
    with a:
        st.info(T(explanation_pl,explanation_en,pl))
    with b:
        st.caption(T('🐍 Python obok: ten kod pokazuje, jak policzyć wynik.','🐍 Python alongside: inspect how the result is computed.',pl))
        st.code(code,language='python')

def source_note(pl,en):
    st.caption(T(pl,en,st.session_state.get('research_lang_pl',True)))

def reading(pl):
    st.session_state['research_lang_pl']=pl
    st.caption(T('ROZDZIAŁ 1 · NAJPIERW PRZECZYTAJ','CHAPTER 1 · READ FIRST',pl))
    st.title(T('Od ankiety do AI: jak socjolog bada komunikację?','From surveys to AI: how do sociologists study communication?',pl))
    st.markdown(T('**Cel:** zrozumieć trzy sposoby badania świata społecznego i ich ograniczenia, zanim zaczniemy liczyć wyniki. Czytanie: około 5–7 minut.','**Goal:** understand three approaches to studying social life and their limitations before calculating anything. Reading: about 5–7 minutes.',pl))
    st.markdown(T('''### 1. Kiedy badamy postawy, co właściwie mierzymy?

W socjologii **postawa** oznacza względnie utrwalony stosunek do określonego obiektu — np. instytucji, polityki publicznej, technologii albo grupy społecznej. Można wyróżniać aspekty poznawcze (przekonania), afektywne (uczucia) i behawioralne (dyspozycje do działania), ale **jedno pytanie ankietowe nie mierzy automatycznie całej postawy**. Badacz musi zdefiniować, o jaki dokładnie aspekt pyta. Ta decyzja nazywa się **operacjonalizacją**.

Ankieta pozwala zadać wielu respondentom *to samo pytanie* i porównać odpowiedzi. Jeśli próba i wagi są właściwie przygotowane, wyniki mogą odnosić się do określonej populacji. Wywiad pogłębiony pozwala zrozumieć uzasadnienia i kontekst wypowiedzi, choć nie służy automatycznie do szacowania odsetka całego społeczeństwa. Obserwacja daje informacje o działaniach, a nie tylko o deklaracjach. Metody te mogą się uzupełniać.

### 2. Czego dowiadujemy się z komentarzy internetowych?

Wypowiedzi w mediach społecznościowych i komunikatorach są **cyfrowymi śladami komunikacji**, a nie odpowiedziami z losowej próby społeczeństwa. Analiza sentymentu (*sentiment analysis*) próbuje przypisać wypowiedzi wydźwięk pozytywny, negatywny lub neutralny. Analiza emocji (*emotion detection*) szuka takich kategorii jak strach, wdzięczność czy złość. **Stance detection** ustala stanowisko wobec *konkretnej* tezy, np. „Uniwersytety powinny ograniczyć korzystanie z AI”. Negatywny sentyment nie oznacza sprzeciwu wobec tej tezy: ktoś może pisać z oburzeniem, że ograniczenia są zbyt surowe.

W analizie słownikowej komputer sprawdza słowa w **słowniku sentymentu** (lista wyrażeń z przypisanymi wagami). Gdy słownik nie zna wyrażenia lub nie rozumie ironii, wynik może być mylący. Inne rozwiązanie to klasyfikator trenowany na danych oznaczonych przez ludzi. **TF-IDF** służy do zamiany słów na cechy liczbowe, a **regresja logistyczna** wykorzystuje te cechy do obliczania wyniku klasyfikacji. Sama TF-IDF nie rozpoznaje uczuć. BERT to model językowy uwzględniający kontekst słów, lecz także może popełniać błędy i wymaga sprawdzenia na odpowiednich danych.

### 3. Co z relacjami społecznymi?

Z rozmowy grupowej można próbować odtworzyć **sieć interakcji**: osoby przedstawiamy jako węzły, a określony rodzaj kontaktu jako krawędzie. Najważniejsze jest podanie reguły tworzenia krawędzi. Wysłanie komuś wiadomości **nie dowodzi przyjaźni ani zaufania**. Osoba z największą liczbą wiadomości nie musi być najskuteczniejszym koordynatorem. Do tego potrzebna jest również analiza treści, kontekstu i rzeczywistych działań.

### 4. Dlaczego łączymy metody?

W swoim artykule o grupie WhatsApp z okresu zagrożenia powodziowego we Wrocławiu (2024) **Berenika Dyczek** opisuje podejście łączące analizę tekstu, sentymentu oraz funkcji i stylu komunikacji z identyfikacją liderów. Artykuł zestawia **TextBlob z BERT-em**. Różne rozkłady odpowiedzi modeli nie dowodzą same w sobie, który model rozpoznał rzeczywiste emocje lepiej. Potrzebna jest walidacja, np. ręczne kodowanie próby wypowiedzi.

W tym laboratorium porównamy **ankietę (Pew Research Center)**, **publiczne komentarze z GoEmotions** i **opublikowane wyniki wrocławskiego studium przypadku**. To trzy różne populacje i różne pytania badawcze. Nie będziemy traktować ich procentów jako jednego pomiaru.''', '''### 1. What do sociologists measure when they study attitudes?

An **attitude** is a relatively enduring evaluation of a particular object, such as a policy, institution or technology. Cognitive (beliefs), affective (feelings), and behavioural (readiness to act) aspects can be distinguished, but **a single survey item does not automatically measure the whole attitude**. Researchers must define the aspect they aim to observe. This is called **operationalisation**.

Surveys ask many respondents the *same question*. With appropriate sampling, survey weights and quality controls, findings can describe a defined population. In-depth interviews investigate meanings and justifications; they are not automatically representative measures. Observation focuses on action rather than declaration. These approaches are complementary.

### 2. What can we learn from online comments?

Social media comments and chats are **digital traces of communication**, not responses from a random population sample. **Sentiment analysis** estimates positive, negative or neutral tone. **Emotion detection** identifies categories such as fear or gratitude. **Stance detection** estimates whether a text supports or opposes a *specific proposition*. Negative sentiment does not automatically mean opposition: a person may angrily oppose a ban, while another angrily supports it.

A **sentiment lexicon** contains words with preassigned valence weights. Lexicons can miss irony, unfamiliar words and context. A **classifier** can instead learn patterns from human-annotated examples. **TF-IDF** converts word occurrences into numerical features; **logistic regression** learns weights to classify observations. TF-IDF itself does not identify emotions. BERT is a contextual language model, but still requires careful evaluation using annotated examples.

### 3. What about social relationships?

Researchers can model interaction networks: people become nodes and *defined interactions* become edges. The edge rule must be explicit. Sending a message **does not demonstrate friendship or trust**. The most active participant may not be the most effective coordinator. Message content and actual actions matter too.

### 4. Why combine approaches?

In her chapter on a Wrocław WhatsApp group during the 2024 flood threat, **Berenika Dyczek** combines textual, sentiment and communication-function analyses with identification of coordination roles. The chapter compares **TextBlob and BERT**. Different distributions do not by themselves prove either model is more accurate; independent validation is needed.

This lab compares **Pew Research Center survey results**, **publicly annotated GoEmotions Reddit comments** and **published Wrocław case-study findings**. They represent different populations and answer different research questions. They must never be treated as interchangeable estimates.''',pl))
    st.caption(T('Podstawa teoretyczna: Dyczek (2025), s. 141–166, zwłaszcza część o metodach tradycyjnych, TextBlob/BERT i identyfikacji liderów.','Core reading: Dyczek (2025), pp. 141–166, especially traditional methods, TextBlob/BERT and leadership identification.',pl))
    st.divider()
    st.markdown(T('### Mapa metod: wybierz właściwe narzędzie','### Method map: choose the appropriate tool',pl))
    rows=[
        (T('Ankieta','Survey',pl),T('Jakie stanowisko deklarują respondenci?','What position do respondents report?',pl),T('Dane ankietowe i dobór próby','Survey responses and sampling',pl)),
        (T('Wywiad','Interview',pl),T('Dlaczego ludzie tak myślą?','Why do people think so?',pl),T('Kontekst i interpretacja','Context and interpretation',pl)),
        (T('Sentyment','Sentiment',pl),T('Jaki wydźwięk ma tekst?','What is the tone?',pl),T('Tekst + model / reguły','Text + model / rules',pl)),
        (T('Stance detection','Stance detection',pl),T('Czy tekst popiera konkretną tezę?','Does text support a proposition?',pl),T('Tekst + jasno określony cel','Text + defined target',pl)),
        (T('SNA','SNA',pl),T('Jakie interakcje łączą ludzi?','How are actors connected?',pl),T('Węzły, krawędzie i definicja relacji','Nodes, edges and tie definition',pl)),
    ]
    st.dataframe(pd.DataFrame(rows,columns=[T('Metoda','Method',pl),T('Pytanie','Question',pl),T('Dane','Evidence',pl)]),hide_index=True,use_container_width=True)
    st.caption(T(
        '**Metoda** to sposób badania. **Pytanie** pokazuje, czego można się tym sposobem dowiedzieć. '
        '**Dane** to materiał potrzebny, by odpowiedzieć.',
        '**Method** is the research approach. **Question** shows what it can answer. '
        '**Evidence** is the material needed to answer it.', pl))
    st.markdown(T('### Sprawdź rozumienie','### Check your understanding',pl))
    q=st.radio(T('Chcesz oszacować odsetek dorosłych popierających określony przepis. Co jest najbliższe temu celowi?','You want the share of adults supporting a particular policy. What is the closest method?',pl),[T('Reprezentatywne badanie ankietowe','Representative survey',pl),T('Policzenie negatywnych komentarzy','Counting negative comments',pl),T('Liczba wiadomości na grupie','Number of messages in a chat',pl)],key='read_quiz')
    if st.button(T('Sprawdź odpowiedź','Check',pl),key='read_check'):
        if q.startswith(('Reprezentatywne', 'Representative')):
            st.success(T('Trafny wybór.', 'That is the right choice.', pl))
        st.write(T(
            '**Odpowiedź: reprezentatywna ankieta.** Pytamy odpowiednio dobranych dorosłych o poparcie '
            'dla konkretnego przepisu. Liczba komentarzy opisuje aktywność lub wydźwięk tekstów i nie pozwala '
            'oszacować odsetka dorosłych popierających przepis.',
            '**Answer: a representative survey.** Ask a suitable sample of adults whether they support '
            'the specific policy. Comment counts describe posting activity or tone and cannot estimate '
            'the percentage of adults who support the policy.', pl))
    with st.expander(T('📚 Źródła i dodatkowe czytanie','📚 Sources and further reading',pl)):
        st.markdown(f'- {ARTICLE}\n- [European Social Survey]({ESS_SOURCE}) — {T("ankiety o postawach w Europie", "European attitude surveys",pl)}\n- [World Values Survey]({WVS_SOURCE}) — {T("dane i kwestionariusze (część pobrań wymaga rejestracji)","data and questionnaires (some downloads require registration)",pl)}\n- [Pew Research Center]({PEW_SOURCE}) — {T("konkretny pomiar postaw", "published attitude measures",pl)}\n- [GoEmotions]({GOEMO_SOURCE}) — {T("rzeczywisty zbiór komentarzy Reddit", "real annotated Reddit comments",pl)}')

def survey(pl):
    st.caption(T('ROZDZIAŁ 2 · PRAWDZIWE DANE ANKIETOWE','CHAPTER 2 · REAL SURVEY RESULTS',pl))
    st.title(T('Badanie postaw — sprawdź prawdziwe wyniki ankiety','Attitude research — explore a real survey',pl))
    st.markdown(T('''### Najpierw teoria: co właściwie pyta ankieta?

W tym przykładzie badamy **deklarowaną opinię o prawnej dopuszczalności aborcji** — nie całą postawę, nie osobiste doświadczenie respondenta i nie emocjonalny ton jego wypowiedzi. Pytanie Pew Research Center rozróżnia odpowiedzi „legalna we wszystkich lub większości przypadków” oraz „nielegalna we wszystkich lub większości przypadków”. To **konkretna operacjonalizacja**. Wyniki dotyczą dorosłych w **Stanach Zjednoczonych** i nie mówią, jaki odsetek mieszkańców Polski ma taką opinię.

Następnie możesz sprawdzić, czy odpowiedzi różnią się między grupami wieku lub płci. Pamiętaj, że to **opublikowane wyniki zagregowane** (odsetki), a nie dostęp do odpowiedzi konkretnych respondentów. Wykresy korzystają z odsetków podanych przez Pew. Nie są symulowane.

**Pytanie do refleksji:** czy ktoś, kto odpowiada „legalna w większości przypadków”, musi popierać każdą możliwą zmianę prawa? Nie — dlatego dokładne brzmienie pytania ma znaczenie.''','''### Read first: what is a survey actually asking?

We measure **reported views on whether abortion should be legal**, not the respondent's entire attitude, life experience or emotional tone. Pew Research Center distinguishes between "legal in all or most cases" and "illegal in all or most cases". This is a **specific operationalisation**. The figures concern **US adults**, not adults in Poland.

Explore how published estimates vary by age and gender. The data are **published aggregate percentages**, not individual respondent records. The figures displayed below are actual results reported by Pew, not fabricated survey respondents.

**Think about it:** does saying "legal in most cases" imply support for every possible legal proposal? No. Survey question wording matters.''',pl))
    st.markdown(f'**{T("Źródło danych","Data source",pl)}:** [Pew Research Center — Public Opinion on Abortion (2026)]({PEW_SOURCE}). {T("Badanie dorosłych Amerykanów: 20–26 stycznia 2026; strona z wynikami: 12 marca 2026.","US adults surveyed 20–26 January 2026; results page 12 March 2026.",pl)}')
    sel=st.radio(T('Który przekrój danych chcesz przeanalizować?','Which view would you like to explore?',pl),[T('Wiek','Age',pl),T('Płeć','Gender',pl),T('Zmiana w czasie','Time trend',pl)],horizontal=True)
    if sel in ['Wiek','Age']:
        df=PEW_AGE.copy();x='age'
    elif sel in ['Płeć','Gender']:
        df=PEW_GENDER.copy();x='group'
    else:
        df=PEW_HISTORY.copy();x='year'
    fig=go.Figure()
    fig.add_trace(go.Bar(x=df[x],y=df.legal,name=T('Legalna we wszystkich / większości przypadków','Legal in all / most cases',pl),marker_color='#218F9C',text=df.legal.astype(str)+'%',textposition='outside'))
    fig.add_trace(go.Bar(x=df[x],y=df.illegal,name=T('Nielegalna we wszystkich / większości przypadków','Illegal in all / most cases',pl),marker_color='#E18F73',text=df.illegal.astype(str)+'%',textposition='outside'))
    fig.update_layout(barmode='group',height=390,margin=dict(t=35,b=60,l=24,r=20),yaxis=dict(title=T('Odsetek respondentów (%)','Percentage of respondents (%)',pl),range=[0,105]),xaxis_title=T('Grupa respondentów / rok','Respondent group / year',pl),legend=dict(orientation='h',y=-0.25),font=dict(size=12))
    st.plotly_chart(fig,use_container_width=True)
    st.caption(T('Wyniki są zaokrąglone i nie muszą sumować się do 100% (np. brak odpowiedzi). To NIE są dane z internetowych komentarzy.','Values are rounded and need not sum to 100% (e.g. nonresponses). These are NOT online-comment data.',pl))
    st.markdown(T('### 🧪 Symulacja: co się stanie, jeśli zmienimy sformułowanie pytania?','### 🧪 Simulation: what if we change question wording?',pl))
    st.write(T('Poniższy eksperyment pokazuje **wyłącznie zmianę narzędzia pomiaru**. Nie przewiduje rzeczywistych odpowiedzi respondentów.','This experiment changes **the measurement question only**. It does not predict actual respondent responses.',pl))
    item=st.select_slider(T('Wybierz treść pytania','Choose survey wording',pl),options=[0,1,2],format_func=lambda x:[T('Dopuszczalność prawa','Legal status',pl),T('Autonomia decyzyjna','Decision-making autonomy',pl),T('Ochrona zdrowia','Health protection',pl)][x])
    prompts=[T('Czy aborcja powinna być prawnie dopuszczalna we wszystkich lub większości przypadków?','Should abortion be legal in all or most cases?',pl),T('Czy popierasz zasadę, że decyzje medyczne powinny uwzględniać autonomię osoby zainteresowanej?','Do you support considering personal autonomy in medical decisions?',pl),T('Czy ochrona zdrowia pacjentki powinna być priorytetem w sytuacjach medycznych?','Should patient health be a priority in medical emergencies?',pl)]
    st.info('**'+T('Aktualne pytanie:', 'Current question:',pl)+'** '+prompts[item])
    st.warning(T('Nie można przenosić wyniku 60% z pierwszego pytania na pozostałe: dotyczą innych konstruktów i nie mamy tu nowych wyników ankiety.','The 60% estimate for the first question cannot be reused for the others: they measure different constructs, and no new responses are available.',pl))
    two_columns_code('To rzeczywisty przykład tego, jak przegląda się **opublikowane procenty**, nie pojedynczych ludzi. Kod operuje na podanych danych zagregowanych.', 'This example operates on **published aggregate percentages**, not individual respondent records.',f'''import pandas as pd
# Pew, USA, January 2026:
summary = pd.DataFrame({{
    "answer": ["legal", "illegal"],
    "percent": [60, 38]
}})
print(summary)
''',pl)
    st.markdown(T('**Zadanie badawcze:** Wybierz dwie grupy wieku. Czy różnią się w deklarowanym poparciu dla legalności aborcji? Czy na podstawie tych danych można wywnioskować, co czują respondenci?','**Research task:** Compare two age groups. Do their reported views differ? Can these figures tell us what respondents feel?',pl))
    st.text_area(T('Twoja interpretacja (w tej sesji)','Your interpretation (in this session)',pl),key='survey_notes',height=100)
    worked_example(
        'W grupie 18–29 lat **66%** uznało, że aborcja powinna być legalna we wszystkich lub większości przypadków. '
        'W grupie 50–64 lata było to **57%**. To różnica **9 punktów procentowych** w deklarowanej opinii. '
        'Żeby zbadać emocje lub uzasadnienia, trzeba byłoby zapytać o nie osobno.',
        'Among adults aged 18–29, **66%** said abortion should be legal in all or most cases, compared with '
        '**57%** among those aged 50–64. That is a **9 percentage point** difference in reported views. '
        'Emotions or reasons would require separate questions.', pl)

def public_comments(pl):
    st.caption(T('ROZDZIAŁ 3 · PRAWDZIWE DANE INTERNETOWE','CHAPTER 3 · REAL ONLINE COMMENTS',pl))
    st.title(T('Od komentarza do danych: GoEmotions','From online comments to data: GoEmotions',pl))
    st.markdown(T('''### Przeczytaj przed eksperymentem

**GoEmotions** to korpus 58 009 komentarzy z serwisu Reddit, ręcznie oznaczonych kategoriami emocjonalnymi (27 emocji i etykieta neutralności). Jego oficjalna, przefiltrowana część testowa liczy **5427 komentarzy**. Każdy tekst może mieć **kilka etykiet** jednocześnie. Etykieta pokazuje, jak wypowiedź została zakodowana w zbiorze, a **nie daje bezpośredniego dostępu do rzeczywistych uczuć autora**.

Poniższe komentarze są pobierane z oficjalnego, publicznego pliku **test.tsv** przy uruchomieniu aplikacji. Jeśli internet nie działa, pokażemy wyraźny komunikat, a nie zmyślone „prawdziwe” komentarze. Dane z Reddit nie reprezentują społeczeństwa Polski, ani nawet wszystkich użytkowników internetu. To inne źródło niż badana w artykule grupa WhatsApp.

**Etykieta** to nazwa kategorii przypisanej tekstowi. **Anotacja** to czynność nadania takiej etykiety, zwykle według instrukcji. **Wieloetykietowość** oznacza, że jeden komentarz może dostać kilka kategorii.''','''### Read before experimenting

**GoEmotions** is a corpus of 58,009 Reddit comments with human annotations for 27 emotions plus Neutral. Its official filtered **test split contains 5,427 comments**. A comment may carry **multiple labels**. These labels describe annotations, **not direct access to an author's inner feelings**.

The app downloads the official public **test.tsv** during use. If the file cannot be accessed, the app clearly says so rather than inventing "real" comments. Reddit comments are not representative of Polish society or even all internet users. This is a different dataset from the private WhatsApp material in Dyczek's published case study.

A **label** is a category assigned to a text; **annotation** is the process of assigning such categories; **multi-label** means several categories may apply to one text.''',pl))
    st.markdown(f'{T("Oficjalne źródło","Official source",pl)}: [Google Research — GoEmotions]({GOEMO_SOURCE}), [test.tsv]({GOEMO_DATA}).')
    try:
        data,labels=get_public_goemotions()
    except Exception as exc:
        st.error(T('Nie można obecnie pobrać prawdziwych danych GoEmotions. Aplikacja nie zastąpi ich symulacją. Sprawdź dostęp do internetu lub adres źródła.', 'Could not download the official GoEmotions dataset. No simulated data will be substituted. Check internet access and the source URL.',pl))
        st.caption(f'Technical detail: {type(exc).__name__}')
        st.code('''import pandas as pd
url = "https://raw.githubusercontent.com/google-research/google-research/master/goemotions/data/test.tsv"
df = pd.read_csv(url, sep="\\t", header=None)
print(len(df))''',language='python')
        return
    st.success(T(f'Pobrano {len(data):,} prawdziwych komentarzy z oficjalnej części testowej.',f'Loaded {len(data):,} real comments from the official test split.',pl))
    st.markdown(T('### A. Eksploruj jeden komentarz','### A. Explore one comment',pl))
    i=st.slider(T('Numer komentarza','Comment index',pl),0,len(data)-1,0,key='real_comment_index')
    item=data.iloc[i]
    st.info(str(item['text']))
    st.write(T('**Źródłowe etykiety ludzkie:** ','**Human reference labels:** ',pl)+(', '.join(item['names']) or '—'))
    st.caption(T('To pojedynczy komentarz. Wykres poniżej dotyczy całej części testowej.','This is one comment. The chart below refers to the entire test split.',pl))
    st.markdown(T('### B. Zmień filtr — jak zmieni się zbiór?','### B. Change the filter — what happens to the dataset?',pl))
    x=st.slider(T('Minimalna liczba etykiet na komentarz','Minimum labels per comment',pl),1,4,1,key='true_label_count')
    filt=data[data.names.map(len)>=x]
    c1,c2=st.columns(2)
    c1.metric(T('Komentarze spełniające warunek','Comments meeting the condition',pl),len(filt))
    c2.metric(T('Udział w części testowej','Share of test split',pl),f'{100*len(filt)/len(data):.1f}%')
    counts=data.names.map(len).value_counts().sort_index()
    cfig=go.Figure(go.Bar(x=[str(z) for z in counts.index],y=counts.values,marker_color='#218F9C',text=counts.values,textposition='outside'))
    cfig.update_layout(height=280,xaxis_title=T('Liczba etykiet przypisana jednemu komentarzowi','Number of labels per comment',pl),yaxis_title=T('Liczba komentarzy w całym zbiorze testowym','Number of comments in the entire test split',pl),margin=dict(t=20,b=60,l=30,r=15),yaxis=dict(rangemode='tozero'))
    st.plotly_chart(cfig,use_container_width=True)
    st.caption(T('Wykres pozostaje rozkładem CAŁEJ części testowej. Suwak zmienia liczbę komentarzy w filtrze, ale nie historyczne anotacje.','Chart shows the WHOLE test split. Slider changes the filtered count but does not change original annotations.',pl))
    worked_example(
        'Przy minimum 2 komentarz z trzema etykietami przejdzie przez filtr. Komentarz z jedną etykietą odpadnie. '
        '„Dokładnie dwie” w zadaniu D znaczy, że komentarz z trzema etykietami już się nie kwalifikuje.',
        'With a minimum of 2, a comment with three labels passes and a comment with one label is excluded. '
        '“Exactly two” in task D excludes the three-label comment as well.', pl,
        label=('Przykład działania filtra', 'Example of how the filter works'))
    st.markdown(T('### C. Jakie kategorie pojawiają się w wybranym podzbiorze?','### C. Which labels occur in the selected subset?',pl))
    freq=Counter(y for row in filt.names for y in row)
    top=freq.most_common(12)
    if top:
        fig=go.Figure(go.Bar(x=[p[1] for p in top][::-1],y=[p[0] for p in top][::-1],orientation='h',marker_color='#5CA5AA'))
        fig.update_layout(height=430,xaxis_title=T('Liczba komentarzy z etykietą w wybranym podzbiorze','Comments carrying label in selected subset',pl),yaxis_title=T('Etykieta emocji','Emotion label',pl),margin=dict(l=20,r=20,b=60,t=18))
        st.plotly_chart(fig,use_container_width=True)
    st.caption(T('To LICZBY WYSTĄPIEŃ ETYKIET, nie odsetki rozłącznych kategorii. Jeden tekst może zasilać wiele słupków.','These count LABEL OCCURRENCES, not mutually exclusive proportions. One comment may contribute to several bars.',pl))
    two_columns_code('Kod Python pokazuje filtr po liczbie etykiet; komentarze w test.tsv są prawdziwe i pobierane z Google Research.','Python code filters comments by their number of labels; test.tsv contains official public data.',f'''# df contains the official GoEmotions test split
# label_list is a list of labels for each comment
minimum = {x}
filtered = data[data["label_list"].apply(len) >= minimum]
print(len(filtered))''',pl)
    st.markdown(T('### D. Zadanie — dwie etykiety, jeden komentarz',
                  '### D. Task — two labels, one comment', pl))
    st.caption(T('Wybierz przykład poniżej. Każdy ma dokładnie dwie etykiety ze zbioru GoEmotions.',
                 'Choose an example below. Each one has exactly two labels from GoEmotions.', pl))
    two_label_comments = data.loc[data['names'].map(len).eq(2), ['text', 'names']]
    if two_label_comments.empty:
        st.info(T('W tej części zbioru nie ma komentarzy z dokładnie dwiema etykietami.',
                  'This split contains no comments with exactly two labels.', pl))
        return

    example_number = st.selectbox(
        T('Przykład do zadania', 'Example for the task', pl),
        options=range(len(two_label_comments)),
        format_func=lambda index: (
            f'{index + 1}. {two_label_comments.iloc[index]["text"][:75]}'
        ),
        key='two_label_comment_example',
    )
    example = two_label_comments.iloc[example_number]
    st.info(example['text'])
    st.markdown(T('**Etykiety przypisane przez ludzi**',
                  '**Labels assigned by people**', pl))
    for label in example['names']:
        st.markdown(f'- **{label}**')
    st.markdown(T('Które słowa lub fragmenty komentarza uzasadniają każdą z dwóch etykiet? '
                  'Czy któraś etykieta Cię nie przekonuje? Jakiego kontekstu potrzebujesz, aby to ocenić?',
                  'Which words or phrases support each label? Is either label unconvincing? '
                  'What context would you need to judge it?', pl))
    st.text_area(T('Moja interpretacja', 'My interpretation', pl),
                 key='online_notes', height=85)
    worked_example(
        '**Przykład wymyślony:** „Dzięki, że przyszłaś. Cieszę się, że znów się widzimy”. „Dzięki” '
        'uzasadnia etykietę **gratitude** (wdzięczność), a „cieszę się” uzasadnia **joy** (radość). '
        'W komentarzu z zadania wskaż własne fragmenty. Jeśli podejrzewasz ironię, pomogłaby wcześniejsza wypowiedź.',
        '**Invented example:** “Thanks for coming. I’m happy to see you again.” “Thanks” supports '
        '**gratitude**, while “I’m happy” supports **joy**. Find your own evidence in the selected '
        'comment. If you suspect irony, an earlier reply or post could help you judge it.', pl)

def sentiment_theory(pl):
    """Student reading that precedes the published method comparison."""
    st.markdown(T("""### Teoria: TextBlob, BERT i rola kontekstu

Zdanie „Woda jest już przy drzwiach” może przekazywać informację i ostrzegać. **Sentyment** opisuje wydźwięk tekstu. **Funkcja wypowiedzi** mówi, co ona robi w rozmowie, np. informuje, ostrzega, prosi o pomoc lub mobilizuje. Gdy badamy emocje autora, same etykiety sentymentu są jedną z możliwych wskazówek.

#### Dwie skale w porównaniu

| Wynik | Skala |
|---|---|
| **Wykres zmian sentymentu w artykule** (BERT, il. 4, s. 157–158) | **−2 do +2** |
| Surowa biegunowość zwracana przez TextBlob | −1 do +1 |

**Kategorie sentymentu są umowne.** Ich liczbę i sposób przypisywania ustala się dla danego badania lub modelu. Można użyć trzech kategorii albo pięciu, jeśli chce się dodatkowo rozróżnić siłę wydźwięku. Gdy kategorie tworzy się z wyniku liczbowego, można uznać za neutralny wynik równy zero albo cały przedział wokół zera. Wybór tej reguły może zmienić odsetek wiadomości oznaczonych jako neutralne.

#### Jak działa TextBlob?

Domyślny analizator **PatternAnalyzer** korzysta ze słownika i reguł. Szuka rozpoznawalnych słów i wyrażeń oraz oblicza ich łączny wkład w **biegunowość** tekstu. W artykule wyniki TextBlob zestawiono w trzech kategoriach: negatywnej, neutralnej i pozytywnej.

Reguły mogą uwzględniać najbliższe otoczenie słowa. Na przykład w angielskim *good* ma dodatni wydźwięk, a *not good* zawiera negację, która zmienia jego ocenę. Wynik bliski zera może się pojawić zarówno wtedy, gdy tekst zawiera niewiele rozpoznawalnych ocen, jak i wtedy, gdy dodatnie i ujemne oceny się równoważą. Polski tekst w przykładach poniżej ilustruje mechanizm. Domyślny analizator jest przeznaczony do tekstów angielskich.

#### Co zmienił Transformer i jak działa BERT?

Transformer to architektura, czyli sposób zbudowania modelu. BERT wykorzystuje **samouwagę**, dzięki której reprezentacja fragmentu zdania może zależeć od innych jego fragmentów, także tych stojących po nim. Tekst dzieli się na **tokeny**, np. słowa lub ich części. Model uczy się zależności między nimi na dużych zbiorach tekstów.

Podczas treningu wstępnego BERT uczył się m.in. uzupełniać zasłonięte tokeny. W zdaniu „Mieszkańcy poczuli […] gdy potwierdzono koniec zagrożenia” słowa po luce pomagają przewidzieć np. „ulgę”. Dostosowanie modelu do klasyfikacji sentymentu polega na uczeniu go przypisywania etykiet na podstawie przykładów. Konkretna wersja klasyfikatora może mieć np. trzy lub pięć kategorii.

W porównaniu ze słownikiem i lokalnymi regułami zmienia się sposób oceny. Model może użyć **wyuczonych zależności w całym podanym tekście**. Odpowiedź „Tak, już jest” może oznaczać ulgę po pytaniu o przyjazd pomocy albo niepokój po pytaniu o wodę w piwnicy. Wskazówki z poprzedniej wiadomości są dostępne, jeśli podano ją modelowi razem z odpowiedzią.

**Jak powstała skala na wykresie?** Na potrzeby ilustracji 4 wyniki klasyfikacji BERT przeliczono na wartości liczbowe. Dolny kraniec oznacza wydźwięk bardzo negatywny, a górny bardzo pozytywny.
""","""### Theory: TextBlob, BERT and the role of context

“The water has reached the front door” can give information and serve as a warning. **Sentiment** describes the tone of a text. **Communicative function** describes what an utterance does, such as informing, warning, requesting help or mobilising people. When studying an author’s emotions, sentiment labels are one possible source of evidence.

#### Two scales in the comparison

| Result | Scale |
|---|---|
| **Sentiment over time in the chapter** (BERT, Fig. 4, pp. 157–158) | **−2 to +2** |
| Raw polarity returned by TextBlob | −1 to +1 |

**Sentiment categories are conventions.** The number of categories and the rules for assigning them are defined for a particular study or model. You can use three categories, or five to distinguish degrees of intensity. When turning a numeric score into categories, neutral might mean exactly zero or a range around zero. That choice can change the share of messages labelled neutral.

#### How does TextBlob work?

The default **PatternAnalyzer** uses a lexicon and rules. It looks for recognised words and expressions and combines their contributions into a raw **polarity** score. The chapter reports the TextBlob results in three categories: negative, neutral and positive.

Rules can use a word’s immediate surroundings. For example, *good* has positive tone, and the negation in *not good* can change its contribution to the score. A score close to zero can arise when the text contains few recognised evaluations or when positive and negative evaluations balance each other. The default analyser is intended for English texts.

#### What changed with the Transformer, and how does BERT work?

A Transformer is a model architecture. BERT uses **self-attention**, so a representation of part of a sentence can depend on other parts, including words that follow it. The model splits the text into **tokens**, such as words or word fragments, and learns relationships between them from large collections of text.

During pre-training, one task BERT learned was to predict masked tokens. In “Residents felt […] once officials confirmed the danger had passed”, words after the gap suggest an answer such as “relief”. Adapting the model for sentiment classification involves training it to assign labels from examples. A particular classifier may use three categories, five, or another set.

Compared with a lexicon and local rules, the classification can draw on **learned relationships throughout the supplied text**. The reply “Yes, it has” can suggest relief after a question about help arriving or concern after a question about water reaching the basement. The earlier message is available as evidence when it is included in the model’s input.

**How was the chart scale constructed?** The BERT classification results were converted to numeric values for Figure 4. The lower end represents very negative tone, and the upper end very positive tone.
""", pl))

    st.markdown(T("""#### Sześć fikcyjnych wiadomości z czatu

Poniższe oceny pokazują możliwe interpretacje na potrzeby zajęć. Kolumna BERT zakłada klasyfikator, który ma etykietę neutralną.

| Wiadomość | Podejście słownikowe (TextBlob) | Podejście kontekstowe (BERT) |
|---|---|---|
| „Przy szkole są worki z piaskiem.” | Mało jawnych ocen, więc możliwy wynik bliski zera. | Neutralna informacja o miejscu. Może pełnić funkcję organizacyjną. |
| „Sytuacja nie jest dobra.” | Prosta negacja może zmienić wkład słowa „dobra”. | Całe wyrażenie sugeruje ocenę negatywną. |
| „Woda jest już przy drzwiach.” | Opis stanu może dać wynik bliski zera. | Woda przy drzwiach i słowo „już” mogą sugerować zagrożenie. |
| „Świetnie, kolejna droga zamknięta.” | „Świetnie” może przesunąć wynik w stronę dodatnią. | Zestawienie pochwały z utrudnieniem może wskazywać na ironię. |
| „Baliśmy się w nocy, ale woda już opada.” | Słowo o obawie może obniżyć wynik. | „Ale” i „już” sygnalizują zmianę od obawy do możliwej ulgi. |
| „Tak, już jest.” | Mało rozpoznawalnych sygnałów oceny. | Interpretacja zależy przede wszystkim od poprzedniego pytania. |
""","""#### Six fictional chat messages

The labels below illustrate plausible readings for this exercise. The BERT column assumes a classifier with a neutral label.

| Message | Lexicon-based approach (TextBlob) | Contextual approach (BERT) |
|---|---|---|
| “The sandbags are outside the school.” | Few explicit evaluations, so the score may be close to zero. | Neutral information about a location. Its function may be to coordinate action. |
| “The situation is not good.” | Simple negation can change the contribution of “good”. | The whole phrase suggests a negative evaluation. |
| “The water has already reached the front door.” | A description of conditions may score close to zero. | Water at the door and “already” may signal danger. |
| “Great, another road is closed.” | “Great” may push the score in a positive direction. | The contrast between praise and disruption may signal irony. |
| “We were afraid at night, but the water is going down now.” | Words expressing fear may lower the score. | “But” and “now” signal a shift from fear to possible relief. |
| “Yes, it has.” | Few recognisable clues to tone. | The reading depends mainly on the preceding question. |
""", pl))
    st.markdown(T(
        '**Sprawdź się.** Jak obie metody mogłyby ocenić „Super, syrena znów wyje. Ktoś wie, czy to próba?” '
        'Co nadawca robi za pomocą tego pytania i jaki kontekst pomógłby Ci zinterpretować wydźwięk?',
        '**Check your understanding.** How might the two approaches assess “Great, the siren is going off again. Does anyone know if it’s a test?” '
        'What is the sender doing with the question, and what context would help you interpret the tone?', pl))
    worked_example(
        'Słownik może wykorzystać „super” jako dodatnią wskazówkę. Zestawienie tej pochwały z „znów wyje” '
        'może sugerować ironię albo irytację. Pytanie służy sprawdzeniu informacji. '
        'Pomogłoby wcześniejsze ogłoszenie o syrenie lub odpowiedzi na czacie.',
        'The lexicon may treat “great” as a positive clue. Pairing it with “going off again” could suggest irony or irritation. '
        'The sender is trying to verify information. An earlier announcement about the siren or replies in the chat would help.', pl)
    st.caption(T(
        'Źródła teorii: [dokumentacja TextBlob](https://textblob.readthedocs.io/en/stable/api_reference.html) '
        'i [Devlin i in. (2019), artykuł wprowadzający BERT](https://aclanthology.org/N19-1423/).',
        'Theory sources: [TextBlob documentation](https://textblob.readthedocs.io/en/stable/api_reference.html) '
        'and [Devlin et al. (2019), the BERT paper](https://aclanthology.org/N19-1423/).', pl))


def comparison(pl):
    st.caption(T('ROZDZIAŁ 4 · PORÓWNANIE METOD Z ARTYKUŁU','CHAPTER 4 · METHODS COMPARED IN THE PAPER',pl))
    st.title(T('Jak to samo badanie zmienia się wraz z metodą?','How does the method change the findings?',pl))
    sentiment_theory(pl)
    st.markdown(T("""### Wyniki z artykułu

Berenika Dyczek porównała TextBlob i BERT na wiadomościach z grupy WhatsApp podczas zagrożenia powodziowego we Wrocławiu w 2024 r. Wykres przedstawia wyniki opublikowane w rozdziale. Kategorie TextBlob i BERT mają różny zakres: jedna metoda ma trzy klasy, druga pięć.

**Jak ocenić trafność?** Porównaj etykiety obu metod z ręcznym kodowaniem tej samej próbki, według wspólnych reguł. Miary takie jak precision, recall i F1 można wtedy policzyć na podstawie zgodności z tym kodowaniem.

**Co jest jednostką analizy?** W analizie sentymentu tutaj jest to wiadomość. W ankiecie jednostką jest respondent, a w analizie sieci można analizować osoby i połączenia między nimi. Ustal, czy formułujesz wniosek o wydźwięku tekstów, deklaracjach ludzi, czy kontaktach.
""","""### Published findings

Berenika Dyczek compared TextBlob and BERT on WhatsApp messages from the 2024 flood threat in Wrocław. The chart shows results published in the chapter. The TextBlob and BERT class systems differ in scope: one uses three categories and the other five.

**How can you assess accuracy?** Compare both sets of labels with manual coding of the same sample under shared rules. You can then calculate metrics such as precision, recall and F1 using that coding as the reference.

**What is the unit of analysis?** Here, sentiment analysis looks at messages. A survey looks at respondents, and a network analysis may look at people and the links between them. Check whether your conclusion concerns the tone of texts, what people report, or who contacted whom.
""", pl))
    st.caption(ARTICLE)
    view=st.radio(T('Wybierz model opisany w artykule','Choose a model reported in the article',pl),['TextBlob','BERT'],horizontal=True)
    d=ARTICLE_TEXTBLOB if view=='TextBlob' else ARTICLE_BERT
    labels={'Neutral':'Neutralny','Positive':'Pozytywny','Negative':'Negatywny','Very negative':'Bardzo negatywny','Very positive':'Bardzo pozytywny'}
    fig=go.Figure(go.Bar(x=[labels.get(k,k) if pl else k for k in d],y=list(d.values()),text=[f'{v:g}%' for v in d.values()],textposition='outside',marker_color=['#B2CAD0' if 'Neutral' in k else '#3B93A6' if 'Positive' in k else '#DE8976' for k in d]))
    fig.update_layout(height=320,yaxis=dict(range=[0,105],title=T('Procent komunikatów według klasyfikacji modelu','Percent of messages per model class',pl)),xaxis_title=T('Klasa sentymentu','Sentiment class',pl),margin=dict(l=20,r=20,b=45,t=15))
    st.plotly_chart(fig,use_container_width=True)
    st.info(T('To jest rozkład klas przypisanych przez model. Nie jest to pomiar odsetka osób odczuwających daną emocję.', 'These are model-assigned class frequencies, not percentages of people genuinely experiencing emotions.',pl))
    st.markdown(T('### Symulacja: kiedy zgłosić wiadomość do sprawdzenia?',
                  '### Simulation: when should a message be flagged for review?', pl))
    st.write(T(
        'Próg to minimalny wynik, od którego klasyfikator zgłasza wiadomość jako wyrażającą strach. '
        'Przy niższym progu więcej wiadomości trafia do sprawdzenia. Porównaj dwa progi na tych samych '
        '12 fikcyjnych wiadomościach. Wyniki modelu i etykiety odniesienia przygotowano na potrzeby ćwiczenia.',
        'The threshold is the minimum score at which the classifier flags a message as expressing fear. '
        'Lower thresholds send more messages for review. Compare two thresholds on the same '
        '12 fictional messages. The scores and reference labels were constructed for this exercise.', pl))
    cases = [
        ('Boję się zejść do piwnicy, bo woda nadal rośnie.',
         'I’m scared to go down to the basement because the water is still rising.', .94, True),
        ('Czy ktoś może ze mną zostać? Panikuję, gdy słyszę syreny.',
         'Could someone stay with me? I panic when I hear the sirens.', .87, True),
        ('Woda jest już przy drzwiach. Nie wiem, co robić.',
         'The water has reached the door. I don’t know what to do.', .76, True),
        ('Boję się, ale zostanę tu z mamą.',
         'I’m afraid, but I’m staying here with my mum.', .68, True),
        ('Nie mogę zasnąć. A jeśli wał puści w nocy?',
         'I can’t sleep. What if the barrier breaks tonight?', .58, True),
        ('Co chwilę sprawdzam, czy jeszcze działa telefon. Oby nie trzeba było uciekać.',
         'I keep checking whether my phone still works. I hope we won’t have to leave.', .43, True),
        ('Ćwiczenie: wpisz „Boję się powodzi” jako przykład zdania.',
         'Exercise: type “I’m scared of the flood” as an example sentence.', .82, False),
        ('Bez obaw, to tylko próba syren.',
         'Don’t worry, it’s just a siren test.', .62, False),
        ('Pilne: woda na ulicy. Objazd od strony szkoły.',
         'Urgent: water on the road. Take the diversion by the school.', .51, False),
        ('Raport: służby sprawdzają wał po podniesieniu poziomu wody.',
         'Report: crews are inspecting the barrier after the water level rose.', .40, False),
        ('Worki są przy wejściu od strony boiska.',
         'The sandbags are at the entrance by the playing field.', .21, False),
        ('Dzięki za pomoc przy rozładunku!',
         'Thanks for helping unload!', .12, False),
    ]

    scenario = st.radio(
        T('Wybierz cel zespołu', 'Choose the team’s goal', pl),
        options=('support', 'limited'),
        format_func=lambda value: {
            'support': T('Wsparcie mieszkańców: najważniejsze są przeoczenia',
                         'Resident support: missing fear is the main concern', pl),
            'limited': T('Mały zespół: najważniejsze są fałszywe alarmy',
                         'Small team: false alarms are the main concern', pl),
        }[value],
        key='fear_review_scenario',
    )
    missed_weight, false_alarm_weight = (3, 1) if scenario == 'support' else (1, 3)
    st.caption(T(
        f'Punkty kosztu w tej symulacji: {missed_weight} za przeoczenie, '
        f'{false_alarm_weight} za fałszywy alarm. Niższy koszt oznacza lepsze dopasowanie do wybranego celu.',
        f'Cost in this simulation: {missed_weight} points per missed case and '
        f'{false_alarm_weight} per false alarm. Lower cost means a better fit for the selected goal.', pl))
    left, right = st.columns(2)
    with left:
        threshold_a = st.slider(T('Próg A', 'Threshold A', pl), 0.10, 0.95, 0.40, 0.05,
                                key='fear_threshold_a')
    with right:
        threshold_b = st.slider(T('Próg B', 'Threshold B', pl), 0.10, 0.95, 0.75, 0.05,
                                key='fear_threshold_b')

    scores = [case[2] for case in cases]
    reference = [case[3] for case in cases]
    predictions = [[score >= threshold for score in scores] for threshold in (threshold_a, threshold_b)]
    metric_rows = []
    for name, predicted in zip(('A', 'B'), predictions):
        tp = sum(flag and actual for flag, actual in zip(predicted, reference))
        fp = sum(flag and not actual for flag, actual in zip(predicted, reference))
        fn = sum(not flag and actual for flag, actual in zip(predicted, reference))
        cost = missed_weight * fn + false_alarm_weight * fp
        metric_rows.append((name, sum(predicted), tp, fp, fn, cost))
    st.dataframe(pd.DataFrame(metric_rows, columns=[
        T('Próg', 'Threshold', pl), T('Do sprawdzenia', 'Flagged for review', pl),
        T('Trafne wykrycia', 'Correct detections', pl),
        T('Fałszywe alarmy', 'False alarms', pl), T('Przeoczenia', 'Missed cases', pl),
        T('Koszt błędów', 'Error cost', pl),
    ]), hide_index=True, use_container_width=True)

    st.markdown(T(
        '**Jak czytać tabelę progów?**\n\n'
        '- **Próg** to granica zgłoszenia. **Do sprawdzenia** to wszystkie zgłoszone wiadomości.\n'
        '- **Trafne wykrycia** to zgłoszenia zgodne z etykietą strachu. **Fałszywe alarmy** to zgłoszenia '
        'bez strachu w etykiecie odniesienia. **Przeoczenia** to wiadomości ze strachem według etykiety, których próg nie wykrył.\n'
        '- **Koszt błędów** to suma punktów za przeoczenia i fałszywe alarmy według reguły wybranego zespołu.',
        '**How to read the threshold table**\n\n'
        '- **Threshold** is the cutoff. **Flagged for review** counts all flagged messages.\n'
        '- **Correct detections** are flags that match the fear reference label. **False alarms** are flags without '
        'a fear reference label. **Missed cases** have a fear reference label but fall below the threshold.\n'
        '- **Error cost** adds up points for missed cases and false alarms under the selected team’s rule.', pl))

    def label(value):
        return T('Strach', 'Fear', pl) if value else T('Brak strachu', 'No fear', pl)

    with st.expander(T('Pokaż wiadomości, etykiety i decyzje obu progów',
                       'Show messages, reference labels and both decisions', pl)):
        rows = [(i + 1, case[0 if pl else 1], case[2], label(case[3]),
                 label(predictions[0][i]), label(predictions[1][i]))
                for i, case in enumerate(cases)]
        st.dataframe(pd.DataFrame(rows, columns=[
            'ID', T('Wiadomość', 'Message', pl), T('Wynik modelu', 'Model score', pl),
            T('Etykieta odniesienia', 'Reference label', pl),
            T('Decyzja A', 'Decision A', pl), T('Decyzja B', 'Decision B', pl),
        ]), hide_index=True, use_container_width=True)
        st.caption(T(
            '**ID** to numer przykładu. **Wynik modelu** to liczba porównywana z progiem. **Etykieta odniesienia** '
            'to ocena przyjęta w ćwiczeniu. **Decyzje A i B** pokazują zgłoszenie przy odpowiadającym im progu.',
            '**ID** identifies the example. **Model score** is the number compared with the threshold. '
            '**Reference label** is the judgement supplied for the exercise. **Decisions A and B** show '
            'whether the message was flagged at the corresponding threshold.', pl))

    st.markdown(T(
        '**Zadanie**\n\n'
        '1. Porównaj A i B. Wybierz próg dla danego zespołu i uzasadnij go liczbą przeoczeń, alarmów i kosztem.\n'
        '2. W tabeli znajdź po jednym przeoczeniu i fałszywym alarmie przy dowolnym progu. Podaj ich ID '
        'i wyjaśnij, co w tekście mogło zmylić model.\n'
        '3. Zmień cel zespołu, pozostawiając oba progi. Czy Twój wybór się zmienia? Wyjaśnij, jakich danych '
        'potrzebujesz przed zastosowaniem takiego progu w prawdziwym czacie.',
        '**Task**\n\n'
        '1. Compare A and B. Choose a threshold for your team and justify it using missed cases, false alarms and cost.\n'
        '2. Find one missed case and one false alarm in the table at either threshold. Give their IDs and '
        'explain what might have misled the model.\n'
        '3. Switch the team’s goal and keep both thresholds fixed. Does your choice change? Explain what '
        'data you would need before applying such a threshold to a real chat.', pl))
    st.text_area(T('Moja decyzja i uzasadnienie', 'My decision and reasoning', pl),
                 key='fear_threshold_notes', height=120)
    worked_example(
        'Przy progach **A = 0,40** i **B = 0,75** zespół wsparcia wybrałby **A**. Ma on 0 przeoczeń i 4 fałszywe alarmy '
        '(koszt 4), a B ma 3 przeoczenia i 1 alarm (koszt 10). Dla małego zespołu lepszy jest **B** (koszt 6 zamiast 12). '
        'Przy B wiadomość nr 6 jest przeoczeniem. Obawa wynika z aluzji do ucieczki. Nr 7 jest fałszywym alarmem. '
        'Wyrażenie „Boję się” jest cytatem z polecenia. Przed użyciem progu na prawdziwym czacie sprawdziłabym go '
        'na próbce wiadomości oznaczonych niezależnie przez ludzi.',
        'At **A = 0.40** and **B = 0.75**, the support team would choose **A**. It has 0 misses and 4 false alarms '
        '(cost 4), while B has 3 misses and 1 false alarm (cost 10). For the small team, **B** is better (cost 6 instead of 12). '
        'At B, message 6 is a miss. The concern is implied by the possibility of having to leave. Message 7 is a false alarm. '
        '“I’m scared” is quoted within an instruction. Before using the threshold on a real chat, I would check it '
        'against a sample labelled independently by people.', pl)
    st.markdown(T('### Sprawdź, co porównujesz','### Check what you are comparing',pl))
    st.dataframe(pd.DataFrame([
        (T('Pew 2026','Pew 2026',pl),T('Dorośli respondenci w USA','Adult respondents in US',pl),T('Deklaracja o prawie aborcyjnym','Reported view about abortion law',pl)),
        (T('GoEmotions','GoEmotions',pl),T('Komentarze Reddit','Reddit comments',pl),T('Etykiety emocji kodowane przez ludzi','Human-coded emotion labels',pl)),
        (T('Dyczek 2025','Dyczek 2025',pl),T('Wiadomości w grupie WhatsApp','WhatsApp group messages',pl),T('Sentyment przypisany przez modele','Model-assigned sentiment',pl)),
    ],columns=[T('Źródło','Source',pl),T('Jednostka analizy','Unit of analysis',pl),T('Co mierzymy?','What is measured?',pl)]),hide_index=True,use_container_width=True)
    st.warning(T('Nie porównuj odsetka popierających legalną aborcję w ankiecie z odsetkiem pozytywnych wiadomości w kryzysowym czacie. To nie jest ta sama zmienna ani ta sama populacja.', 'Do not compare the survey percentage supporting legal abortion with the percentage of positive messages in a crisis chat. These measure different variables in different populations.',pl))
    st.caption(T(
        '**Źródło** wskazuje, skąd pochodzą dane. **Jednostka analizy** mówi, co liczymy lub klasyfikujemy, '
        'np. osobę albo wiadomość. **Co mierzymy?** wskazuje cechę przypisaną tej jednostce.',
        '**Source** shows where the data came from. **Unit of analysis** says what is counted or classified, '
        'such as a person or a message. **What is measured?** names the characteristic assigned to that unit.', pl))
    st.text_area(T('Zapisz wniosek: dlaczego potrzebujemy więcej niż jednej metody?','Write your conclusion: why do we need more than one method?',pl),key='comparison_notes',height=100)
    worked_example(
        'Ankieta pokazuje, jakie stanowisko deklarują respondenci. Analiza sentymentu pokazuje, jaki wydźwięk model '
        'przypisuje wiadomościom. Sieć kontaktów pokazuje, kto do kogo pisał. Jeśli chcę sprawdzić, kto organizował '
        'pomoc, łączę mapę kontaktów z lekturą wiadomości i szukam próśb, podziału zadań oraz odpowiedzi.',
        'A survey shows what position respondents report. Sentiment analysis shows what tone a model assigns to '
        'messages. A contact network shows who wrote to whom. To see who organised help, I would use the network '
        'alongside the messages and look for requests, assignments and replies.', pl)
    with st.expander(T('Wszystkie źródła i linki','All sources and links',pl)):
        st.markdown(f'- {ARTICLE}\n- [Pew — Public Opinion on Abortion]({PEW_SOURCE})\n- [GoEmotions — Google Research]({GOEMO_SOURCE})\n- [European Social Survey]({ESS_SOURCE})\n- [World Values Survey]({WVS_SOURCE})')
