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
    st.markdown(T('### Sprawdź rozumienie','### Check your understanding',pl))
    q=st.radio(T('Chcesz oszacować odsetek dorosłych popierających określony przepis. Co jest najbliższe temu celowi?','You want the share of adults supporting a particular policy. What is the closest method?',pl),[T('Reprezentatywne badanie ankietowe','Representative survey',pl),T('Policzenie negatywnych komentarzy','Counting negative comments',pl),T('Liczba wiadomości na grupie','Number of messages in a chat',pl)],key='read_quiz')
    if st.button(T('Sprawdź odpowiedź','Check',pl),key='read_check'):
        st.success(T('Ankieta z właściwym doborem próby może szacować odsetek w określonej populacji.','A survey with appropriate sampling can estimate a share in a defined population.',pl)) if q.startswith(('Reprezentatywne','Representative')) else st.warning(T('Komentarze nie stanowią automatycznie reprezentatywnej próby ludności.','Comments are not automatically a representative sample of residents.',pl))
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
    st.text_area(T('Twoja interpretacja (pozostaje w przeglądarce)','Your interpretation (stays in this session)',pl),key='survey_notes',height=100)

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
    st.markdown(T('**Zadanie:** Wybierz komentarz z dwiema etykietami. Czy oba oznaczenia są dla Ciebie przekonujące? Czego nie wiemy o osobie, która go napisała?','**Task:** Find a comment with two labels. Are both annotations convincing? What can we not know about the author?',pl))
    st.text_area(T('Moja interpretacja','My interpretation',pl),key='online_notes',height=85)

def comparison(pl):
    st.caption(T('ROZDZIAŁ 4 · PORÓWNANIE METOD Z ARTYKUŁU','CHAPTER 4 · METHODS COMPARED IN THE PAPER',pl))
    st.title(T('Jak to samo badanie zmienia się wraz z metodą?','How does the method change the findings?',pl))
    st.markdown(T('''### Najpierw przeczytaj

W artykule Bereniki Dyczek o komunikacji podczas zagrożenia powodziowego zestawiono analizy **TextBlob** i **BERT** zastosowane do komunikatów z grupy WhatsApp. TextBlob daje w artykule trzy kategorie: pozytywną, negatywną i neutralną. Model BERT przedstawiono w pięciu kategoriach od bardzo negatywnej do bardzo pozytywnej. **Nie wolno zestawiać słupków jeden do jednego**, jakby etykiety były identyczne.

**Co bada ankieta?** Deklarowane stanowisko wobec sformułowanego pytania w określonej populacji. **Co bada sentyment?** Modelowy wydźwięk konkretnych tekstów. **Co bada sieć?** Zdefiniowane interakcje między aktorami. Zmiana narzędzia zmienia mierzony konstrukt — czasem także samą jednostkę analizy.

Ważne ograniczenie: widząc inne rozkłady TextBlob i BERT, **nie możemy automatycznie uznać BERT za dokładniejszy**. Trzeba zestawić przewidywania z ręcznie zakodowaną próbą i wyliczyć wskaźniki jakości, np. precision, recall oraz F1. Nie znamy emocji autorów wyłącznie na podstawie ich postów.

**Wyniki poniżej pochodzą z publikacji, nie z nowego uruchomienia modeli.** Nie przetwarzamy tutaj prywatnych wiadomości.''','''### Read first

In Berenika Dyczek's published study of WhatsApp communication during the Wrocław 2024 flood threat, **TextBlob** and **BERT** were used to classify message sentiment. The paper reports three TextBlob categories (positive, negative, neutral) and five BERT categories (very negative to very positive). **These are not identical class systems**, so their bars cannot be directly matched category by category.

**What does a survey measure?** Reported position on a clearly formulated question in a defined population. **What does sentiment measure?** Model-assigned tone of particular texts. **What does a network represent?** Operationally defined interactions between actors. Changing a method can change the construct and unit of analysis.

Different TextBlob and BERT distributions **do not automatically demonstrate greater accuracy**. Predictions would need independent validation with manually annotated messages and metrics such as precision, recall and F1. A text alone does not reveal the author's inner feelings.

**The percentages below are published results, not a fresh run of either model.** No private WhatsApp messages are processed here.''',pl))
    st.caption(ARTICLE)
    view=st.radio(T('Wybierz model opisany w artykule','Choose a model reported in the article',pl),['TextBlob','BERT'],horizontal=True)
    d=ARTICLE_TEXTBLOB if view=='TextBlob' else ARTICLE_BERT
    labels={'Neutral':'Neutralny','Positive':'Pozytywny','Negative':'Negatywny','Very negative':'Bardzo negatywny','Very positive':'Bardzo pozytywny'}
    fig=go.Figure(go.Bar(x=[labels.get(k,k) if pl else k for k in d],y=list(d.values()),text=[f'{v:g}%' for v in d.values()],textposition='outside',marker_color=['#B2CAD0' if 'Neutral' in k else '#3B93A6' if 'Positive' in k else '#DE8976' for k in d]))
    fig.update_layout(height=320,yaxis=dict(range=[0,105],title=T('Procent komunikatów według klasyfikacji modelu','Percent of messages per model class',pl)),xaxis_title=T('Klasa sentymentu','Sentiment class',pl),margin=dict(l=20,r=20,b=45,t=15))
    st.plotly_chart(fig,use_container_width=True)
    st.info(T('To jest rozkład klas przypisanych przez model. Nie jest to pomiar odsetka osób odczuwających daną emocję.', 'These are model-assigned class frequencies, not percentages of people genuinely experiencing emotions.',pl))
    st.markdown(T('### 🧪 Symulacja: zmiana decyzji metodologicznej','### 🧪 Simulation: changing a research decision',pl))
    st.write(T('Zmień próg w **hipotetycznym** klasyfikatorze i zobacz, kiedy tekst zostaje uznany za wyrażający strach. To osobny eksperyment; nie są to wyniki BERT-a z artykułu.','Change a threshold in a **hypothetical** classifier and see when it flags fear. This is a separate simulation, not BERT scores from the paper.',pl))
    vals=[0.13,0.44,0.58,0.76,0.90]
    threshold=st.slider(T('Próg klasyfikacji strachu','Fear classification threshold',pl),0.1,0.95,0.50,0.05,key='compare_threshold')
    a,b=st.columns([1.2,0.8])
    with a:
        f=go.Figure(go.Bar(x=[f'#{i}' for i in range(1,6)],y=vals,marker_color=['#238F95' if z>=threshold else '#B4C7CB' for z in vals]))
        f.add_hline(y=threshold,line_dash='dash',line_color='#D57B69',annotation_text=T('Próg','Threshold',pl))
        f.update_layout(height=265,yaxis=dict(range=[0,1],title=T('Wynik klasyfikatora','Classifier score',pl)),xaxis_title=T('Hipotetyczna wiadomość','Hypothetical message',pl),margin=dict(t=10,b=35,l=20,r=20))
        st.plotly_chart(f,use_container_width=True)
    with b:
        st.metric(T('Wiadomości oznaczone jako strach','Messages flagged as fear',pl),sum(z>=threshold for z in vals))
        st.caption(T('Niższy próg oznacza zwykle więcej wykryć, ale może też zwiększyć liczbę fałszywych alarmów. Bez prawdziwych etykiet nie policzymy F1.', 'A lower threshold usually flags more messages and may create more false positives. Without reference labels we cannot compute F1.',pl))
    st.code(f'''scores = [0.13, 0.44, 0.58, 0.76, 0.90]
threshold = {threshold:.2f}
flags = [score >= threshold for score in scores]
print(flags, sum(flags))''',language='python')
    st.markdown(T('### Sprawdź, co porównujesz','### Check what you are comparing',pl))
    st.dataframe(pd.DataFrame([
        (T('Pew 2026','Pew 2026',pl),T('Dorośli respondenci w USA','Adult respondents in US',pl),T('Deklaracja o prawie aborcyjnym','Reported view about abortion law',pl)),
        (T('GoEmotions','GoEmotions',pl),T('Komentarze Reddit','Reddit comments',pl),T('Etykiety emocji kodowane przez ludzi','Human-coded emotion labels',pl)),
        (T('Dyczek 2025','Dyczek 2025',pl),T('Wiadomości w grupie WhatsApp','WhatsApp group messages',pl),T('Sentyment przypisany przez modele','Model-assigned sentiment',pl)),
    ],columns=[T('Źródło','Source',pl),T('Jednostka analizy','Unit of analysis',pl),T('Co mierzymy?','What is measured?',pl)]),hide_index=True,use_container_width=True)
    st.warning(T('Nie porównuj odsetka popierających legalną aborcję w ankiecie z odsetkiem pozytywnych wiadomości w kryzysowym czacie. To nie jest ta sama zmienna ani ta sama populacja.', 'Do not compare the survey percentage supporting legal abortion with the percentage of positive messages in a crisis chat. These measure different variables in different populations.',pl))
    st.text_area(T('Zapisz wniosek: dlaczego potrzebujemy więcej niż jednej metody?','Write your conclusion: why do we need more than one method?',pl),key='comparison_notes',height=100)
    with st.expander(T('Wszystkie źródła i linki','All sources and links',pl)):
        st.markdown(f'- {ARTICLE}\n- [Pew — Public Opinion on Abortion]({PEW_SOURCE})\n- [GoEmotions — Google Research]({GOEMO_SOURCE})\n- [European Social Survey]({ESS_SOURCE})\n- [World Values Survey]({WVS_SOURCE})')
