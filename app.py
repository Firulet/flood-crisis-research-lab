"""Flood Crisis Lab | first-year Data and Society | bilingual, privacy-preserving.
Run: streamlit run app.py
"""
import math
from collections import Counter

import networkx as nx
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from research_modules import reading, survey, public_comments, comparison, worked_example

from engine import (PEOPLE, PHASES, PHASES_PL, records, graph, measure,
                    filter_messages, csv_bytes, scenario_score)

st.set_page_config(page_title='Flood Crisis Lab | Data & Society',page_icon='🌊',layout='wide',initial_sidebar_state='expanded')
st.markdown('''<style>
.block-container{padding-top:2rem;padding-bottom:3rem;max-width:1370px}
[data-testid="stSidebar"]{background:#edf5f6}
h1,h2,h3{color:#19334b;letter-spacing:-.02em}
.stButton>button[kind="primary"]{border-radius:16px;font-weight:650}
[data-testid="stExpander"]{border-radius:13px;border:1px solid #d6e5e9}
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:16px}
section[data-testid="stSidebar"] h2{color:#19334b}
.mission{background:#e8f4f2;border-left:5px solid #189f94;border-radius:8px;padding:13px 17px;margin:12px 0}
.note{background:#f0f4fc;border-radius:8px;padding:13px 17px;margin:12px 0}
[data-testid="stMetric"]{background:#f3f7fa;border-radius:12px;padding:11px}
</style>''',unsafe_allow_html=True)

LANG=st.sidebar.radio('🌍 Language / Język',['English','Polski'],horizontal=True)
PL=LANG=='Polski'
def T(pl,en):return pl if PL else en

def intro(number,title_pl,title_en,goal_pl,goal_en):
    st.caption(f'{T("MISJA","MISSION")} {number} / 6')
    st.title(T(title_pl,title_en))
    st.markdown(f'<div class="mission"><b>{T("Cel badawczy","Research goal")}:</b> {T(goal_pl,goal_en)}</div>',unsafe_allow_html=True)

def help_def(pl,en):
    with st.expander(T('📖 Wyjaśnienie pojęcia — kliknij','📖 Explain the term — click')):
        st.write(T(pl,en))

MENU_PL=['Start: Twoja misja','📖 Teoria: przeczytaj','📊 Prawdziwe ankiety','🌐 Komentarze z internetu','🔬 Metody z artykułu','1. Czytaj komunikaty','2. Buduj sieć relacji','3. Znajdź liderów','4. Gra: decyzje kryzysowe','5. Laboratorium sentymentu','6. Raport badawczy']
MENU_EN=['Start: Your mission','📖 Theory: read first','📊 Real surveys','🌐 Online comments','🔬 Methods in the paper','1. Read the messages','2. Build the network','3. Find the leaders','4. Game: Crisis decisions','5. Sentiment studio','6. Research report']
menu=MENU_PL if PL else MENU_EN
page=st.sidebar.radio(T('Wybierz etap gry','Select a mission'),menu,index=0)
st.sidebar.divider()
st.sidebar.caption(T('Misje sieciowe: 34 symulowane wiadomości i 12 fikcyjnych ról. Dodatkowe rozdziały: opublikowane wyniki Pew i prawdziwe komentarze GoEmotions pobierane z oficjalnego źródła. Nie publikujemy prywatnego czatu.', 'Network missions: 34 synthetic messages and 12 fictional roles. Additional chapters: published Pew results and real GoEmotions comments loaded from the official source. No private chat is published.'))
st.sidebar.progress(sum(st.session_state.get(k,False) for k in ['m1','m2','m3','m4','m5','m6'])/6,text=T('Ukończone misje (część gry)','Completed game missions'))

RS=records()
ROLE_LABEL_PL={'mobilization':'Mobilizacja','offer':'Oferta pomocy','question':'Pytanie','instruction':'Instrukcja','support':'Wsparcie','verification':'Weryfikacja','coordination':'Koordynacja','request':'Prośba','report':'Raport','concern':'Obawa'}
ROLE_LABEL_EN={'mobilization':'Mobilization','offer':'Offer of help','question':'Question','instruction':'Instruction','support':'Support','verification':'Verification','coordination':'Coordination','request':'Request','report':'Report','concern':'Concern'}
EMOTION_PL={'concern':'Niepokój / obawa','positive':'Pozytywny wydźwięk','negative':'Negatywny wydźwięk','neutral':'Neutralny wydźwięk'}
EMOTION_EN={'concern':'Concern','positive':'Positive tone','negative':'Negative tone','neutral':'Neutral tone'}

def role_text(r):return (ROLE_LABEL_PL if PL else ROLE_LABEL_EN).get(r,r)
def emotion_text(r):return (EMOTION_PL if PL else EMOTION_EN).get(r,r)
def actor(a):return f'{a} · {PEOPLE[a][1 if PL else 0]}'

def open_coding_exercise(messages):
    """Build a codebook from one set of messages and apply it to a second set."""
    by_id = {message['id']: message for message in messages}
    text_key = 'text_pl' if PL else 'text_en'
    state = st.session_state
    saved_codebook = state.get('m1_codebook', ())

    st.subheader(T('A. Stwórz własny klucz kodowania', 'A. Create your own codebook'))
    st.write(T(
        'Przeczytaj cztery fikcyjne wiadomości. Wymyśl trzy kody opisujące, co nadawcy robią za pomocą tekstu. '
        'Każdemu kodowi nadaj nazwę i dopisz regułę: kiedy go stosujesz, a kiedy wybierasz inny.',
        'Read four fictional messages. Invent three codes for what the writers are doing with their words. '
        'Name each code and explain when to use it and when to choose another.'))
    for message_id in (1, 4, 8, 12):
        st.write(f'#{message_id} · {by_id[message_id][text_key]}')
    worked_example(
        'Przykładowy kod to **Mobilizacja**. Stosuję go, gdy nadawca prosi grupę o włączenie się do działania. '
        'Pasuje do wiadomości nr 1, bo „Potrzebujemy osób” jest apelem o pomoc. Samo podziękowanie '
        'za wykonaną pracę zakodowałabym inaczej.',
        'One possible code is **Mobilising**. I use it when the sender asks the group to take part in an action. '
        'It fits message 1 because “We need volunteers” calls for help. I would use a different code for a simple thank-you.',
        PL, label=('Przykład reguły kodowania', 'Example coding rule'))
    with st.form('m1_codebook_form'):
        draft = []
        for i in range(3):
            name, rule = saved_codebook[i] if saved_codebook else ('', '')
            left, right = st.columns([1, 2])
            with left:
                name = st.text_input(T(f'Nazwa kodu {i + 1}', f'Code {i + 1} name'),
                                     value=name, max_chars=60, key=f'm1_code_name_{i}')
            with right:
                rule = st.text_input(T(f'Reguła użycia kodu {i + 1}', f'When to use code {i + 1}'),
                                     value=rule, max_chars=250, key=f'm1_code_rule_{i}')
            draft.append((' '.join(name.split()), rule.strip()))
        save = st.form_submit_button(T('Zapisz klucz i przejdź do B', 'Save the codebook and go to B'))
    if save:
        if any(not name or not rule for name, rule in draft):
            st.error(T('Uzupełnij wszystkie trzy nazwy i reguły.', 'Fill in all three names and rules.'))
        elif len({name.casefold() for name, _ in draft}) != 3:
            st.error(T('Nadaj kodom trzy różne nazwy.', 'Use three distinct code names.'))
        elif tuple(draft) != saved_codebook:
            saved_codebook = tuple(draft)
            state['m1_codebook'] = saved_codebook
            state['m1_codebook_revision'] = state.get('m1_codebook_revision', 0) + 1
            state.pop('m1_own_coding_answers', None)
            state.pop('m1_own_coding_reason', None)
            state['m1'] = False
            st.success(T('Klucz zapisany. W części B zobaczysz swoje trzy kody.',
                         'Codebook saved. Your three codes are now available in B.'))

    st.subheader(T('B. Zakoduj nowe wiadomości', 'B. Code new messages'))
    if not saved_codebook:
        st.caption(T('Najpierw zapisz swój klucz w części A.', 'Save your codebook in A first.'))
        return

    st.write(T(
        'Wybierz po jednym kodzie głównym. Gdy wiadomość pełni dwie funkcje, zdecyduj, która dominuje. '
        'W uzasadnieniu podaj numer jednej trudnej wiadomości i zacytuj fragment, który wpłynął na wybór.',
        'Choose one main code per message. If a message does two things, decide which function dominates. '
        'In your explanation, give the ID of one difficult message and quote the words that guided you.'))
    worked_example(
        'W wiadomości nr 18 zaznaczyłabym **Mobilizację** jako kod główny. „Wolontariusze wykonali świetną pracę” '
        'to pochwała, a „Sprawdźmy kolejny teren” wzywa do dalszego działania. Jeśli Twój klucz daje pierwszeństwo '
        'pochwale, uzasadnij, dlaczego to ona jest najważniejsza dla Twojego pytania badawczego.',
        'I would code message 18 primarily as **Mobilising**. “The volunteers have done great work” is praise, '
        'while “Let us check the next area” calls for further action. If your codebook prioritises praise, '
        'explain why it matters more for your research question.', PL)
    options = (None, 0, 1, 2)
    answers = state.get('m1_own_coding_answers', {})
    revision = state.get('m1_codebook_revision', 0)
    with st.form(f'm1_apply_codebook_{revision}'):
        choices = {}
        for message_id in (7, 11, 18, 31):
            st.write(f'#{message_id} · {by_id[message_id][text_key]}')
            choices[message_id] = st.selectbox(
                T(f'Kod główny dla #{message_id}', f'Main code for #{message_id}'),
                options=options, index=options.index(answers.get(message_id)),
                format_func=lambda value: (
                    T('Wybierz swój kod', 'Choose your code') if value is None
                    else saved_codebook[value][0]
                ),
                key=f'm1_apply_{revision}_{message_id}',
            )
        reason = st.text_area(T('Uzasadnienie trudnej decyzji', 'Explain a difficult decision'),
                              value=state.get('m1_own_coding_reason', ''), height=90,
                              key=f'm1_apply_reason_{revision}')
        submit = st.form_submit_button(T('Zapisz kodowanie', 'Save coding'))
    if submit:
        if any(choice is None for choice in choices.values()) or not reason.strip():
            st.error(T('Przypisz kod każdej wiadomości i uzasadnij jedną decyzję.',
                       'Assign a code to every message and explain one decision.'))
        else:
            state['m1_own_coding_answers'] = choices
            state['m1_own_coding_reason'] = reason.strip()
            state['m1'] = True
            st.success(T('Kodowanie zapisane na czas tej sesji.',
                         'Your coding was saved for this session.'))


def network_figure(G,focus=None,highlight=None,positions=None,removed_node=None):
    pos=positions if positions is not None else nx.spring_layout(G,seed=12,weight='weight',k=0.8)
    xs,ys=[],[]
    lost_x,lost_y=[],[]
    for a,b in G.edges():
        edge_x, edge_y = (lost_x, lost_y) if removed_node in (a, b) else (xs, ys)
        edge_x.extend([pos[a][0], pos[b][0], None])
        edge_y.extend([pos[a][1], pos[b][1], None])
    fig=go.Figure()
    fig.add_trace(go.Scatter(x=xs,y=ys,mode='lines',line=dict(width=1.5,color='#a5bdc5'),hoverinfo='skip',showlegend=False))
    if lost_x:
        fig.add_trace(go.Scatter(x=lost_x,y=lost_y,mode='lines',
                                 line=dict(width=3,color='#b23f38',dash='dash'),hoverinfo='skip',showlegend=False))
    colors=[]
    for n in G.nodes:
        if n==removed_node: colors.append('#b23f38')
        elif n==focus: colors.append('#e58452')
        elif highlight and n in highlight: colors.append('#2a9d8f')
        else:colors.append('#3f79a6')
    fig.add_trace(go.Scatter(x=[pos[n][0] for n in G.nodes],y=[pos[n][1] for n in G.nodes],mode='markers+text',text=list(G.nodes),textposition='middle center',textfont=dict(color='white',size=13),marker=dict(size=[32+3*G.degree(n) for n in G.nodes],color=colors,line=dict(width=2,color='white')),customdata=[PEOPLE[n][1 if PL else 0] for n in G.nodes],hovertemplate='%{text}: %{customdata}<extra></extra>',showlegend=False))
    fig.update_layout(height=460,margin=dict(l=3,r=3,t=5,b=5),paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',xaxis=dict(visible=False),yaxis=dict(visible=False),dragmode='pan')
    if positions:
        x, y = zip(*positions.values())
        fig.update_xaxes(range=[min(x)-0.25,max(x)+0.25])
        fig.update_yaxes(range=[min(y)-0.25,max(y)+0.25])
    return fig

if page==menu[1]:
    reading(PL)
elif page==menu[2]:
    survey(PL)
elif page==menu[3]:
    public_comments(PL)
elif page==menu[4]:
    comparison(PL)
elif page==menu[0]:
    st.title('🌊 Flood Crisis Lab')
    st.subheader(T('Społeczeństwo, emocje i sieci pomocy podczas zagrożenia powodziowego','Society, emotions and support networks during a flood threat'))
    st.markdown(T('**Jesteś badaczem/badaczką społeczną.** Zbadaj, jak grupa sąsiedzka organizuje działania, wymienia informacje i buduje relacje. Zobacz, jak Twoje decyzje metodologiczne zmieniają wyniki.', '**You are a social researcher.** Investigate how a neighbourhood group coordinates action, shares information and builds relationships. See how your methodological decisions change the results.'))
    c1,c2,c3=st.columns(3)
    c1.metric(T('Fikcyjne role','Fictional roles'),len(PEOPLE))
    c2.metric(T('Scenariuszowe wiadomości','Scenario messages'),len(RS))
    c3.metric(T('Etapy kryzysu','Crisis phases'),len(PHASES))
    st.info(T('**Bezpieczeństwo danych:** Wszystkie teksty, role, połączenia i wyniki tej gry są symulowane. Są inspirowane tematami oryginalnego badania, ale NIE są autentycznymi cytatami, statystykami sieciowymi ani danymi uczestników grupy.','**Data safety:** Every text, actor, connection and computed result in this game is simulated. They are inspired by themes in the original research but are NOT real quotations, network statistics or participant data.'))
    st.markdown(T('### Najpierw: cztery rozdziały z teorią i autentycznymi źródłami','### Start with four evidence-based chapters'))
    st.markdown(T('**📖 Teoria** → **📊 Ankieta Pew** → **🌐 Rzeczywiste komentarze GoEmotions** → **🔬 Twój artykuł i porównanie metod**. Następnie wykonaj sześć misji. Z menu po lewej wybierz dowolny rozdział.', '**📖 Theory** → **📊 Pew survey** → **🌐 Real GoEmotions comments** → **🔬 Published methods comparison**. Then complete six game missions. Pick any chapter from the sidebar.'))
    st.markdown(T('### Sześć misji badawczych','### Six research missions'))
    for ix,(p,e) in enumerate(zip(['Rozpoznaj funkcje wiadomości','Zbuduj i zinterpretuj sieć relacji','Sprawdź, kto jest liderem i dlaczego','Zdecyduj, jak reagować w kryzysie','Eksperymentuj z sentymentem','Napisz miniaturowy raport badawczy'],['Identify functions of messages','Build and interpret a social network','Ask who is a leader and why','Choose how to respond in a crisis','Experiment with sentiment','Write a mini research report']),1):
        st.markdown(f'**{ix}. {p if PL else e}**')
    st.markdown(T('**Związek z artykułem:** Berenika Dyczek, „Analiza sentymentu w sytuacjach kryzysowych. Wykorzystanie AI do badania dynamiki komunikacji w grupach WhatsApp w czasie kryzysu”, w: *Bad AI. Nauka w erze sztucznej inteligencji*, Wrocław 2025, s. 141–166. Artykuł bada rzeczywistą komunikację WhatsApp we Wrocławiu w okresie 16.09–20.10.2024. Gra nie odtwarza tych danych jeden do jednego.', '**Research source:** Berenika Dyczek, “Analiza sentymentu w sytuacjach kryzysowych. Wykorzystanie AI do badania dynamiki komunikacji w grupach WhatsApp w czasie kryzysu”, in *Bad AI. Nauka w erze sztucznej inteligencji*, Wrocław 2025, pp. 141–166. The paper studies real WhatsApp crisis communication in Wrocław, 16 Sep–20 Oct 2024. This game does not reproduce those data one-to-one.'))
    st.info(T('Polecam najpierw wybrać w menu „📖 Teoria: przeczytaj”, a następnie przejść do danych empirycznych.','We suggest opening “📖 Theory: read first” in the menu before exploring the datasets.'))

elif page==menu[5] or st.session_state.pop('goto',None)==1:
    intro(1,'Czytaj jak socjolog, nie jak automat','Read like a sociologist, not a machine','Odróżnij funkcję wiadomości od emocji i sprawdź, czego nie wiemy o autorze.','Separate the communicative function from emotional tone and identify missing context.')
    help_def('**Funkcja komunikacyjna** to rola, jaką pełni wiadomość w rozmowie: może prosić o pomoc, informować, koordynować lub wspierać. **Sentyment** to emocjonalny wydźwięk: pozytywny, negatywny albo neutralny. To dwie różne rzeczy.','**Communicative function** is what a message does: request help, share facts, coordinate or support. **Sentiment** is its positive, negative or neutral tone. They are different things.')
    open_coding_exercise(RS)
    if st.session_state.get('m1_own_coding_answers'):
        with st.expander(T('C. Porównaj z gotowymi etykietami na innych wiadomościach',
                           'C. Compare with suggested labels on other messages')):
            selected=st.selectbox(T('Wybierz przykładową wiadomość','Select a sample message'),[9,10,23,28],format_func=lambda n:f'#{n} — '+next(r['text_pl' if PL else 'text_en'] for r in RS if r['id']==n))
            r=next(r for r in RS if r['id']==selected)
            st.info(r['text_pl' if PL else 'text_en'])
            answers=list(ROLE_LABEL_PL if PL else ROLE_LABEL_EN)
            pick=st.selectbox(T('Jaką funkcję pełni ta wiadomość?','What is the function of this message?'),answers,format_func=role_text,index=0)
            pick_em=st.selectbox(T('Jaki ma wydźwięk?','What is its emotional tone?'),list(EMOTION_PL if PL else EMOTION_EN),format_func=emotion_text)
            if st.button(T('Sprawdź i wyjaśnij','Check and explain'),type='primary'):
                if pick==r['role'] and pick_em==r['emotion']:st.success(T('Funkcja i wydźwięk są zgodne z przykładowymi etykietami.','Both function and tone match the suggested labels.'))
                else:st.warning(T('Porównaj swój wybór z proponowanym kodowaniem. To zadanie interpretacyjne, nie test psychologiczny.','Compare your choice with the suggested coding. This is an interpretive task, not a psychological test.'))
                st.write(T('Przykładowa etykieta funkcji: ','Suggested function label: ')+role_text(r['role']))
                st.write(T('Przykładowy wydźwięk: ','Suggested tone: ')+emotion_text(r['emotion']))
                st.caption(T('Etykiety są opracowane dydaktycznie; nie pochodzą z ręcznej anotacji rzeczywistego czatu.','Labels were authored for teaching; they are not annotations from the original chat.'))
    worked_example(
        'W wiadomości nr 9 „Martwię się” wskazuje na niepokój. Wypowiedź przede wszystkim sygnalizuje obawę. '
        'Słowa o emocjach pomagają rozpoznać wydźwięk. Żeby ocenić, czy wiadomość organizuje grupę, szukam także '
        'prośby o działanie, podziału zadań albo ustalenia terminu.',
        'In message 9, “I am worried” signals concern. Emotion words help identify tone. To tell whether '
        'a message organises the group, I also look for a request to act, an assignment or an agreed time.',
        PL, label=('Przykład funkcji i wydźwięku', 'Example of function and tone'))
    st.markdown(T('**Pytanie badawcze:** Czy samo policzenie pozytywnych i negatywnych słów wystarczy, aby rozpoznać, czy wiadomość pomaga organizować grupę?','**Research question:** Is counting positive and negative words enough to know whether a message helps organize the group?'))
    st.text_area(T('Twoje uzasadnienie', 'Your reasoning'), key='m1_research_notes', height=95)

elif page==menu[6]:
    intro(2,'Kto do kogo pisał podczas powodzi?','Who wrote to whom during the flood threat?',
          'Zbuduj i porównaj sieć kontaktów w fikcyjnym czacie sąsiedzkim.',
          'Build and compare a contact network from a fictional neighbourhood chat.')
    st.write(T(
        'Pracujesz na tych samych fikcyjnych wiadomościach co w misji 1. Kółko oznacza osobę, '
        'a połączenie powstaje, gdy nadawca pisze do konkretnego adresata. Każdą parę nadawca → adresat '
        'liczymy raz w danej fazie. Gdy wiadomości idą w obie strony, liczymy dwa połączenia. '
        'Wpisy skierowane do całej grupy nie tworzą połączenia między dwiema osobami.',
        'Use the same fictional messages as in Mission 1. Each circle is a person. A link appears when '
        'a sender addresses a specific recipient. Count each sender → recipient pair once per phase. '
        'Messages in both directions count as two links. Posts to the entire group do not create a link between two people.'))
    example = next(message for message in RS if message['id'] == 7)
    sample = example['text_pl' if PL else 'text_en']
    source, target = example['sender'], example['target']
    st.info(T(
        f'Przykład · wiadomość #{example["id"]}: „{sample}” Nadawca: {actor(source)}. '
        f'Adresat: {actor(target)}. W sieci zapisujemy {source} → {target}.',
        f'Example · message #{example["id"]}: “{sample}” Sender: {actor(source)}. '
        f'Recipient: {actor(target)}. In the network, record {source} → {target}.'))
    st.caption(T(
        'Połączenie oznacza kontakt w czacie. Z tych danych można sprawdzić, kto do kogo pisał.',
        'A link represents contact in the chat. The data let you check who wrote to whom.'))

    def phase_label(phase):
        return PHASES_PL[phase] if PL else phase

    st.subheader(T('A. Porównaj dwie fazy', 'A. Compare two phases'))
    st.write(T('Sprawdź, w której fazie było więcej połączeń. Odszukaj w tabeli wiadomości jeden przykład kontaktu.',
               'Find which phase has more links. Locate one example of a contact in the message table.'))
    left, right = st.columns(2)
    with left:
        phase_a = st.selectbox(T('Faza A', 'Phase A'), PHASES,
                              format_func=phase_label, key='m2_phase_a')
    with right:
        phases_b = [phase for phase in PHASES if phase != phase_a]
        phase_b = st.selectbox(T('Faza B', 'Phase B'), phases_b, index=1,
                              format_func=phase_label, key='m2_phase_b')
    rows_a = filter_messages(phase_a)
    rows_b = filter_messages(phase_b)
    ga, gb = graph(rows_a), graph(rows_b)
    ma, mb = measure(ga), measure(gb)
    st.dataframe(pd.DataFrame([
        (phase_label(phase), stats['participants'], stats['links'], f"{stats['density']:.2f}")
        for phase, stats in ((phase_a, ma), (phase_b, mb))
    ], columns=[T('Faza', 'Phase'), T('Osoby z połączeniami', 'People with links'),
                T('Połączenia skierowane', 'Directed links'), T('Gęstość', 'Density')]),
        hide_index=True, use_container_width=True)
    st.markdown(T(
        '**Osoby z połączeniami** to osoby, które w tej fazie wysłały lub otrzymały co najmniej jedną '
        'wiadomość adresowaną do konkretnej osoby. Każdą osobę liczymy raz.\n\n'
        '**Połączenia skierowane** liczą różne pary nadawca → adresat w tej fazie. Jeśli B napisze do H '
        'trzy razy, to jeden kontakt **B → H**. Jeśli H odpisze, dochodzi drugi kontakt **H → B**. '
        'To nadal dwie osoby. Wiadomości do całej grupy pomijamy w obu kolumnach.',
        '**People with links** are those who sent or received at least one message addressed to a '
        'specific person in that phase. Each person is counted once.\n\n'
        '**Directed links** count distinct sender → recipient pairs in that phase. If B writes to H '
        'three times, that counts as one link **B → H**. If H replies, that adds a second link **H → B**. '
        'The number of people is still two. Messages to the whole group are excluded from both columns.'))
    st.info(T(
        f'W fazie „{phase_label(phase_a)}” wartość **{ma["links"]}** w kolumnie „Połączenia skierowane” '
        f'to liczba różnych par nadawca → adresat wśród **{ma["participants"]}** osób z połączeniami.',
        f'In the “{phase_label(phase_a)}” phase, **{ma["links"]}** in the “Directed links” column '
        f'is the number of distinct sender → recipient pairs among the **{ma["participants"]}** people with links.'))
    st.caption(T(
        'Gęstość to udział istniejących połączeń we wszystkich możliwych kierunkach między osobami '
        'z co najmniej jednym połączeniem w danej fazie.',
        'Density is the share of all possible directed links that exist among people with at least one link in that phase.'))
    show_b = st.radio(T('Którą sieć obejrzeć?', 'Which network should be displayed?'),
                      (False, True), format_func=lambda value: phase_label(phase_b if value else phase_a),
                      horizontal=True, key='m2_show_b')
    raw_graph, visible_rows = (gb, rows_b) if show_b else (ga, rows_a)
    G = raw_graph.subgraph([node for node in raw_graph if raw_graph.degree(node) > 0]).copy()
    positions = nx.spring_layout(G, seed=12, weight='weight', k=0.8)
    st.plotly_chart(network_figure(G, positions=positions), use_container_width=True, key='m2_phase_network')
    st.caption(T(
        'Wykres pokazuje osoby z co najmniej jednym połączeniem. Jedna linia może oznaczać kontakt w jedną '
        'stronę lub w obie. Kierunek odczytasz z tabeli, od nadawcy do adresata.',
        'The graph shows people with at least one link. A single line can represent contact in one or both '
        'directions. Read the direction in the table from sender to recipient.'))
    st.caption(T(
        'Każdy wiersz tabeli to jedna wiadomość. Wpisy do całej grupy, takie jak wiadomość nr 1, '
        'są w tabeli, ale pomijamy je przy rysowaniu połączeń między osobami.',
        'Each row is one message. Posts to the entire group, such as message 1, are listed in the table '
        'and excluded when drawing person-to-person links.'))
    with st.expander(T('Pokaż wiadomości w wyświetlanej fazie', 'Show messages in the displayed phase'), expanded=True):
        st.dataframe(pd.DataFrame([
            (row['id'], actor(row['sender']), actor(row['target']) if row['target'] else T('Cała grupa', 'Whole group'),
             row['text_pl' if PL else 'text_en']) for row in visible_rows
        ], columns=['ID', T('Nadawca', 'Sender'), T('Adresat', 'Recipient'), T('Wiadomość', 'Message')]),
            hide_index=True, use_container_width=True)

    st.subheader(T('B. Sprawdź, co zmienia brak jednej osoby', 'B. Test what changes when one person is absent'))
    st.write(T('Wybierz osobę. W symulacji pomijamy wiadomości wysłane przez tę osobę i wiadomości do niej '
               'adresowane. Porównaj tę samą fazę na dwóch schematach.',
               'Choose a person. The simulation drops messages sent by or addressed to that person. '
               'Compare the same phase in the two diagrams.'))
    if G.number_of_nodes():
        choices = [None, *sorted(G)]
        who = st.selectbox(T('Osoba do wyłączenia', 'Person to remove'), choices,
                           format_func=lambda value: actor(value) if value else T('Wybierz osobę', 'Choose a person'),
                           key=f'm2_remove_{phase_b if show_b else phase_a}')
        if who is not None:
            lost = sorted((source, target) for source, target in G.edges if who in (source, target))
            altered = G.copy()
            altered.remove_node(who)
            after = measure(altered)
            lost_links = ', '.join(f'**{source} → {target}**' for source, target in lost)
            st.markdown(T(f'Znikają połączenia {lost_links}.', f'The following links disappear: {lost_links}.'))
            left, right = st.columns(2)
            left.metric(T('Połączenia skierowane', 'Directed links'),
                        f'{G.number_of_edges()} → {after["links"]}')
            right.metric(T('Osoby z połączeniami', 'People with links'),
                         f'{G.number_of_nodes()} → {after["participants"]}')
            before_col, after_col = st.columns(2)
            with before_col:
                st.markdown(T('**Przed wyłączeniem**', '**Before removal**'))
                st.caption(T('Czerwone kółko to wybrana osoba. Przerywane linie pokazują kontakty, które znikną.',
                             'The red circle marks the selected person. Dashed lines show the contacts that will disappear.'))
                before_figure = network_figure(G, positions=positions, removed_node=who)
                st.plotly_chart(before_figure, use_container_width=True, key='m2_before_removal')
            with after_col:
                st.markdown(T('**Po wyłączeniu**', '**After removal**'))
                st.caption(T('Pozostałe osoby są w tych samych miejscach. Kółko bez linii oznacza osobę, '
                             'która straciła wszystkie połączenia w tej fazie.',
                             'Remaining people stay in the same positions. A circle without lines marks '
                             'a person who lost all their links in this phase.'))
                st.plotly_chart(network_figure(altered, positions=positions),
                                use_container_width=True, key='network_scenario')

    worked_example(
        'W fazie działań było **10** połączeń, a w fazie przygotowań **7**. W przygotowaniach wiadomość '
        'nr 3 pokazuje **C → A**, czyli pytanie C o miejsce spotkania. Po wyłączeniu C w fazie przygotowań '
        'znikają **C → A** i **A → C**, więc zostaje pięć połączeń. Gęstość była wyższa podczas przygotowań, '
        'bo zrealizowano większą część możliwych kontaktów w tej mniejszej grupie.',
        'There were **10** links during response and **7** during preparation. In preparation, message 3 shows '
        '**C → A**, when C asked where to meet. Removing C from the preparation phase drops **C → A** and '
        '**A → C**, leaving five links. Density was higher during preparation because a larger share of possible '
        'contacts was observed in that smaller group.', PL)
    with st.form('m2_conclusion_form'):
        conclusion = st.text_area(
            T('Wniosek', 'Conclusion'),
            value=st.session_state.get('m2_conclusion', ''),
            help=T('Podaj obie fazy i liczby połączeń, ID jednej wiadomości oraz jedno połączenie utracone po wyłączeniu osoby.',
                   'Give both phases and link counts, one message ID and one link lost when the person was removed.'),
            max_chars=800,
        )
        saved = st.form_submit_button(T('Zapisz wniosek i zalicz misję', 'Save the conclusion and finish the mission'))
    if saved:
        if not conclusion.strip():
            st.error(T('Zapisz wniosek z porównania i symulacji.', 'Write a conclusion from the comparison and simulation.'))
        else:
            st.session_state['m2_conclusion'] = conclusion.strip()
            st.session_state['m2'] = True
            st.success(T('Wniosek zapisany na czas tej sesji.', 'Conclusion saved for this session.'))

    with st.expander(T('📊 Dane rzeczywiste (wyłącznie zagregowana aktywność czasowa)', '📊 Real source (aggregate daily message activity only)')):
        try:
            from pathlib import Path
            agg=pd.read_csv(Path(__file__).parent/'data'/'real_group_daily_volume_approx.csv')
            st.write(T('Ten wykres powstał z przesłanego eksportu grupy, ale zawiera wyłącznie przybliżoną liczbę początków wiadomości tekstowych na dzień. Nie zawiera autorów, treści ani relacji. Część wpisów systemowych i załączników odfiltrowano prostymi regułami; wyniki mają charakter eksploracyjny i nie zastępują ręcznej walidacji.', 'This plot uses the uploaded export, but retains only approximate counts of text-message starts per day. No senders, messages or ties are included. Some system events and attachments were excluded using simple rules; counts are exploratory and not manually validated.'))
            st.bar_chart(agg.set_index('date')['approx_text_message_starts'],height=240)
            st.caption(T('Uwaga: ten rzeczywisty wykres aktywności jest niezależny od powyższej symulowanej sieci.', 'Note: this real activity chart is independent of the synthetic network shown above.'))
        except FileNotFoundError:
            st.info(T('Zagregowane dane nie są dostępne.', 'Aggregated data not available.'))

elif page==menu[7]:
    intro(3,'Kto jest liderem? To zależy od definicji','Who is a leader? It depends on your definition','Porównaj aktywność, liczbę relacji oraz rolę łącznika w sieci.','Compare activity, number of links and brokerage roles in the network.')
    G = graph(RS)
    stats = measure(G)
    messages_by_actor = Counter(row['sender'] for row in RS)
    results = pd.DataFrame([
        {
            'id': person,
            'role': PEOPLE[person][1 if PL else 0],
            'activity': messages_by_actor[person],
            'degree': stats['degree'].get(person, 0),
            'betweenness': stats['betweenness'].get(person, 0),
        }
        for person in PEOPLE
    ])
    indicators = {
        'activity': T('Wysłane wiadomości', 'Messages sent'),
        'degree': T('Połączenia skierowane (stopień)', 'Directed links (degree)'),
        'betweenness': T('Pośrednictwo (betweenness)', 'Betweenness'),
    }
    method = st.radio(T('Według której miary uporządkować wyniki?', 'Which measure should rank the results?'),
                      tuple(indicators), format_func=indicators.get, horizontal=True)
    ranked = results.sort_values(method, ascending=False, kind='stable')
    st.bar_chart(ranked.set_index('id')[[method]].rename(columns=indicators), height=250)
    st.dataframe(
        ranked.round({'betweenness': 3}).rename(columns={'role': T('Rola', 'Role'), **indicators}),
        hide_index=True, use_container_width=True)
    st.markdown(T(
        '**Jak czytać tabelę?**\n\n'
        '- **ID** to litera fikcyjnej postaci na wykresie, np. A. **Rola** opisuje jej zadanie w scenariuszu, np. koordynatorka kryzysowa.\n'
        '- **Wysłane wiadomości** to liczba wszystkich wpisów danej osoby, także do całej grupy. Trzy wpisy do tej samej osoby to trzy wiadomości.\n'
        '- **Połączenia skierowane (stopień)** to liczba różnych kontaktów wychodzących i przychodzących łącznie. '
        'W całym czacie kilka wiadomości od B do A daje jedno połączenie B → A. Odpowiedź A → B daje drugie. Wpisy do całej grupy pomijamy.\n'
        '- **Pośrednictwo (betweenness)** pokazuje, jak często dana osoba leży na najkrótszych ścieżkach między innymi postaciami. '
        'Jeśli najkrótsza droga od X do Z prowadzi przez X → Y → Z, Y pełni na tej ścieżce rolę łącznika. '
        'Wynik opisuje układ połączeń, a faktyczne przekazywanie informacji trzeba sprawdzić w treści wiadomości.',
        '**How to read the table**\n\n'
        '- **ID** is a fictional character’s letter on the graph, such as A. **Role** describes their part in the scenario, such as crisis coordinator.\n'
        '- **Messages sent** counts all posts sent by that person, including posts to the whole group. Three posts to the same person count as three messages.\n'
        '- **Directed links (degree)** adds up distinct incoming and outgoing links. Across the chat, several messages from B to A count as one '
        'B → A link. A reply adds A → B. Posts to the entire group are excluded.\n'
        '- **Betweenness** measures how often a person lies on shortest paths between other characters. If the shortest route from X to Z is '
        'X → Y → Z, Y connects them on that path. The score describes the structure of the network. Checking whether anyone actually '
        'relayed information requires reading the messages.'))
    top_people = ranked.loc[ranked[method].eq(ranked[method].max()), 'id'].tolist()
    st.success(T('Najwyższy wynik według tej miary ma ', 'Highest result on this measure goes to ') +
               ', '.join(actor(person) for person in top_people) + '.')
    st.plotly_chart(network_figure(G, focus=top_people[0] if len(top_people) == 1 else None,
                                   highlight=top_people if len(top_people) > 1 else None),
                    use_container_width=True)
    st.markdown(T(
        '**Zadanie.** Przełącz kolejno wszystkie trzy miary. Wpisz, kto ma najwyższy wynik dla każdej z nich. '
        'Następnie wybierz miarę, która najlepiej odpowiada na pytanie o potencjalnego łącznika. '
        'Uzasadnij wybór i podaj jedną dodatkową informację, którą sprawdzisz przed nazwaniem tej osoby liderem.',
        '**Task.** Switch through all three measures. Record who scores highest on each one. '
        'Then choose the measure that best answers a question about a potential connector. '
        'Explain your choice and name one additional piece of evidence you would check before calling the person a leader.'))
    with st.form('m3_leadership_form'):
        response = st.text_area(
            T('Twoja odpowiedź i uzasadnienie', 'Your answer and reasoning'),
            value=st.session_state.get('m3_response', ''), height=135,
            placeholder=T('Podaj wyniki dla trzech miar, wybierz miarę łącznika i uzasadnij wybór.',
                          'Give the results for all three measures, choose a measure for a connector and explain why.'))
        submitted = st.form_submit_button(T('Zapisz odpowiedź', 'Save answer'), type='primary')
    if submitted:
        if not response.strip():
            st.error(T('Wpisz odpowiedź przed zapisem.', 'Enter your answer before saving.'))
        else:
            st.session_state['m3_response'] = response.strip()
            st.session_state['m3'] = True
            st.success(T('Odpowiedź zapisana w tej sesji. Porównaj ją z przykładem poniżej.',
                         'Answer saved in this session. Compare it with the example below.'))
    worked_example(
        '**A, koordynatorka kryzysowa**, ma najwyższy wynik dla wszystkich trzech miar. '
        'Pytając o potencjalnego łącznika, wybrałabym **pośrednictwo**, bo pokazuje, czy inni są połączeni '
        'krótkimi ścieżkami przechodzącymi przez A. Przeczytałabym też jej wiadomości i odpowiedzi, '
        'żeby sprawdzić, czy proponowała działania i czy inni na nie reagowali.',
        '**A, the crisis coordinator**, has the highest result on all three measures. For a potential connector, '
        'I would choose **betweenness**, which asks whether short paths connecting others run through A. '
        'I would also read her messages and the replies to see whether she proposed actions and how people responded.',
        PL)

elif page==menu[8]:
    intro(4,'Gra decyzyjna: trudna noc','Decision game: a difficult night','Podejmij decyzje, które wspierają współpracę i ograniczają ryzyko dezinformacji.','Choose responses that promote cooperation and reduce misinformation risk.')
    st.markdown(T('Masz rolę moderatora grupy sąsiedzkiej. Twoim zadaniem nie jest „wygrać” debatę, lecz pomóc ludziom bezpiecznie współpracować.','You are a neighbourhood-group moderator. Your goal is not to “win” an argument but to help people cooperate safely.'))
    scenarios=[('source',T('Ktoś publikuje alarmującą informację bez źródła. Co robisz?','Someone posts an alarming claim without a source. What do you do?'),[('spread',T('Przekazuję natychmiast dalej','Forward immediately')),('verify',T('Proszę o źródło i sprawdzam oficjalny komunikat','Ask for evidence and check official updates')),('ignore',T('Usuwam rozmowę bez wyjaśnienia','Delete the conversation without explanation'))]),
               ('support',T('Mieszkanka pisze, że się boi. Jak odpowiadasz?','A resident says they are afraid. How do you respond?'),[('dismiss',T('To przesada, nie panikuj','You are overreacting')),('support',T('Uznaję obawy i podaję sprawdzone informacje','Acknowledge concerns and provide verified information')),('silence',T('Ignoruję jej wypowiedź','Ignore her'))]),
               ('network',T('Osoba z największą liczbą wiadomości zostaje nazwana liderem. Co robisz?','The most active poster is called the leader. What do you do?'),[('assume',T('Przyjmuję to bez sprawdzania','Accept without checking')),('caution',T('Sprawdzam także funkcję wiadomości i relacje','Also examine message functions and connections')),('remove',T('Usuwam ją z analizy','Exclude the actor'))])]
    picks={}
    for key,q,opts in scenarios:
        st.markdown('**'+q+'**'); options=[v for v,l in opts];labels=dict(opts)
        picks[key]=st.radio(q,options,format_func=lambda v:labels[v],key='scenario_'+key,label_visibility='collapsed')
    if st.button(T('Sprawdź decyzje','Review decisions'),type='primary'):
        score=scenario_score(picks)
        st.metric(T('Decyzje zgodne z dobrymi praktykami','Decisions consistent with good practice'),f'{score}/3')
        st.write(T('Najlepiej weryfikować niesprawdzone informacje, reagować empatycznie na obawy oraz oceniać liderów kilkoma kryteriami. To dydaktyczna informacja zwrotna, a nie zmierzony wpływ na zachowanie rzeczywistej grupy.','Good practice is to verify claims, respond empathetically and assess leadership using multiple measures. This is educational feedback, not a measured effect on a real group.'))
        reasons = {
            'source': ('Weryfikacja pozwala ustalić, czy ostrzeżenie można przekazać dalej na podstawie wiarygodnego źródła.',
                       'Verification establishes whether a reliable source supports sharing the alert.'),
            'support': ('Uznanie obaw wspiera rozmówczynię, a sprawdzona informacja daje jej podstawę do decyzji.',
                        'Acknowledging the concern supports the resident, and verified information helps her decide what to do.'),
            'network': ('Treść wiadomości i połączenia pomagają ustalić, czy aktywna osoba organizuje współpracę.',
                        'Message content and links help establish whether an active person is organising cooperation.'),
        }
        best = {'source': 'verify', 'support': 'support', 'network': 'caution'}
        for key, question, options in scenarios:
            result = T('Twój wybór jest trafny.', 'Your choice fits.') if picks[key] == best[key] else T('Porównaj swój wybór.', 'Compare with your choice.')
            st.markdown(f'**{question}** {result} **{dict(options)[best[key]]}**. {T(*reasons[key])}')
        st.session_state['m4']=True
    with st.expander(T('🔎 Co bada tu socjolog?','🔎 What would a sociologist investigate?')):
        st.write(T('Normy komunikacyjne, zaufanie do źródeł, wzajemne wsparcie, koordynację działań i wpływ osób na mobilizację grupy. W rzeczywistym badaniu należałoby porównać dane z obserwacjami i innymi źródłami.','Communication norms, trust, mutual support, coordination and influence on collective mobilization. A real study would triangulate the messages with other evidence.'))

elif page==menu[9]:
    intro(5,'Sentiment Studio: ucz się, zmieniając parametry',
          'Sentiment Studio: learn by changing parameters',
          'Zrozum, co to słownik, sentyment, emocja, próg, klasyfikator, Jaccard i F1.',
          'Understand lexicons, sentiment, emotions, thresholds, classifiers, Jaccard and F1.')
    st.info(T('Wszystkie przykłady i liczby w tej misji są DYDAKTYCZNE, nie pochodzą z prywatnego czatu ani z modelu BERT.',
              'All messages and scores in this mission are TEACHING EXAMPLES, not private chat records or real BERT predictions.'))
    tabs=st.tabs([T('1. Słownik','1. Lexicon'),T('2. TF-IDF','2. TF-IDF'),
                  T('3. Próg AI','3. AI threshold'),T('4. Jaccard i F1','4. Jaccard vs F1')])
    with tabs[0]:
        st.markdown(T('### 📚 Co oznacza słownik sentymentu?', '### 📚 What is a sentiment lexicon?'))
        st.write(T('To lista słów i przypisanych im wag. Im wyższa dodatnia waga, tym silniejszy pozytywny wydźwięk; waga ujemna oznacza negatywny. Wagi są decyzją twórcy słownika, nie obiektywną cechą słowa.',
                   'It is a list of words and weights. Positive weights express positive tone, negative weights express negative tone. The values come from the lexicon designer, not an objective property of language.'))
        left,right=st.columns([1.13,1])
        with left:
            text_input=st.text_area(T('Wpisz wiadomość po angielsku','Enter an English message'),
                 value='The lecture was wonderful but I am terrified about the exam.',height=100)
            pos=st.slider('wonderful',-3,3,2)
            include=st.checkbox(T('Dodaj słowo „terrified” do słownika','Add “terrified” to the lexicon'),value=False)
            neg=st.slider('terrified',-3,3,-2,disabled=not include)
            found=[]
            import re
            tokens=re.findall(r"[a-z']+",text_input.lower())
            if 'wonderful' in tokens:found.append(('wonderful',pos))
            if include and 'terrified' in tokens:found.append(('terrified',neg))
            score=sum(v for _,v in found)
            st.metric(T('Wynik słownika','Lexicon score'),score)
            st.write(T('Klasyfikacja: ','Classification: ')+(T('pozytywna','positive') if score>0 else T('negatywna','negative') if score<0 else T('neutralna według sumy','neutral by sum')))
            st.caption(T('Brak słowa w słowniku nie oznacza braku emocji. Wynik 0 może także oznaczać, że wagi się znoszą.',
                         'A missing word does not mean missing emotion. Zero can also mean opposing weights cancel each other out.'))
        with right:
            import plotly.graph_objects as go
            fig=go.Figure(go.Bar(x=[v for _,v in found],y=[w for w,_ in found],orientation='h',
                                 marker_color=['#249c8d' if v>=0 else '#e07868' for _,v in found]))
            fig.update_layout(height=230,margin=dict(l=12,r=10,t=15,b=15),xaxis_title=T('Waga słowa','Word weight'),
                              yaxis_title=T('Wykryte słowa','Detected words'))
            st.plotly_chart(fig,use_container_width=True)
            st.markdown(T('**Sprawdź:** najpierw pozostaw „terrified” wyłączone, a potem dodaj je i zmień wagę. Co się stało z wynikiem?',
                          '**Try:** first leave “terrified” out, then add it and change its weight. What changed?'))
            st.caption(T('Kod poniżej pokazuje jeden przykład przy wagach +2 i −2, niezależnie od suwaków.', 'The code below shows the +2/−2 example, independent of slider settings.'))
            st.code('''lexicon = {"wonderful": 2, "terrified": -2}
words = ["wonderful", "terrified"]
score = sum(lexicon.get(w, 0) for w in words)
print(score)  # 0''',language='python')
        st.text_area(T('Co zmieniło dodanie słowa do słownika?', 'What changed after adding the word?'),
                     key='m5_lexicon_notes', height=95)
        worked_example(
            'W zdaniu startowym słownik daje **+2**, gdy bierze pod uwagę tylko „wonderful”. '
            'Po dodaniu „terrified” z wagą **−2** wynik to zero. Zdanie nadal łączy pochwałę wykładu i obawę przed egzaminem.',
            'In the starting sentence, the lexicon scores **+2** when it only sees “wonderful”. Adding “terrified” '
            'with a weight of **−2** yields zero. The sentence still contains both praise for the lecture and fear of the exam.', PL)
    with tabs[1]:
        st.markdown(T('### 🧮 TF-IDF: które słowo wyróżnia wiadomość?',
                      '### 🧮 TF-IDF: which word distinguishes a message?'))
        st.write(T('TF oznacza, ile razy słowo pojawia się w jednym tekście. IDF nadaje większą wagę słowom rzadkim w całym zbiorze. TF-IDF zamienia tekst w cechy liczbowe, ale sam NIE rozpoznaje emocji.',
                   'TF counts occurrences in one text. IDF gives more weight to words that appear in fewer documents. TF-IDF turns text into numeric features but does NOT detect emotion by itself.'))
        tf=st.slider(T('Ile razy słowo „flood” występuje w wiadomości?','How often does “flood” appear in this message?'),1,6,3)
        df=st.slider(T('W ilu ze 100 dokumentów pojawia się to słowo?','In how many of 100 documents does the word appear?'),1,100,10)
        import math
        idf=math.log(100/df)
        val=tf*idf
        c1,c2=st.columns([1.1,1])
        with c1:
            st.metric('TF',str(tf))
            st.metric('IDF',f'{idf:.2f}')
            st.metric('TF-IDF',f'{val:.2f}')
            fig=go.Figure(go.Bar(x=['TF','IDF','TF-IDF'],y=[tf,idf,val],marker_color=['#88b9c9','#62aea0','#2671a6']))
            fig.update_layout(height=250,yaxis_title=T('Wartość','Value'),margin=dict(l=12,r=12,t=12,b=25))
            st.plotly_chart(fig,use_container_width=True)
        with c2:
            st.write(T('**Przykład:** jeśli „flood” występuje 3 razy w danej wiadomości, ale tylko w 10 ze 100 tekstów, wynik to 3 × ln(100/10) ≈ 6,91. Zmień suwaki i sprawdź, kiedy wynik rośnie.',
                       '**Example:** when “flood” occurs 3 times in a message and in only 10 of 100 texts, the result is 3 × ln(100/10) ≈ 6.91. Change sliders to explore.'))
            st.code(f"""import math
TF = {tf}
N = 100
DF = {df}
TF_IDF = TF * math.log(N / DF)
print(round(TF_IDF, 2))  # {val:.2f}""",language='python')
            st.caption(T('Uproszczony wzór dydaktyczny; implementacje bibliotek mogą normalizować i wygładzać wyniki.',
                         'Simplified teaching formula; library implementations may apply smoothing and normalization.'))
        st.text_area(T('Kiedy i dlaczego rośnie TF-IDF?', 'When and why does TF-IDF increase?'),
                     key='m5_tfidf_notes', height=95)
        worked_example(
            'Gdy „flood” występuje trzy razy w wiadomości, waga rośnie, jeśli słowo pojawia się w mniejszej liczbie dokumentów. '
            'Przy 10 dokumentach jest wyższa niż przy 50, bo rzadsze słowo bardziej wyróżnia wiadomość.',
            'With “flood” occurring three times in a message, the weight rises when fewer documents contain it. '
            'At 10 documents the weight is higher than at 50 because a rarer word helps distinguish the message.', PL)
    with tabs[2]:
        st.markdown(T('### 🎚️ Co robi klasyfikator?', '### 🎚️ What does a classifier do?'))
        st.write(T('Klasyfikator przydziela etykietę na podstawie cech tekstu. Najpierw przekształcamy tekst na liczby (np. TF-IDF), a następnie model, np. regresja logistyczna, oblicza wynik dla kategorii „strach”.',
                   'A classifier assigns labels from text features. First we transform text into numbers (e.g. TF-IDF), then a model such as logistic regression produces a score for “fear”.'))
        st.caption(T('Przykładowe wyniki modelu — wartości wymyślone do ćwiczenia','Illustrative model scores — invented teaching values'))
        scores=[('M1',.91,True),('M2',.78,True),('M3',.42,True),('M4',.65,False),('M5',.08,False),('M6',.55,True)]
        threshold=st.slider(T('Próg przypisania etykiety','Classification threshold'),0.1,0.95,0.50,0.05)
        rows=[]
        for name,value,actual in scores:
            predicted=value>=threshold
            rows.append({'ID':name,T('Wynik modelu','Model score'):value,T('Ludzka etykieta: strach','Human fear label'):actual,
                         T('Model przewidział strach','Predicted fear'):predicted})
        st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)
        tp=sum(v>=threshold and truth for _,v,truth in scores)
        fp=sum(v>=threshold and not truth for _,v,truth in scores)
        fn=sum(v<threshold and truth for _,v,truth in scores)
        precision=tp/(tp+fp) if tp+fp else 0
        recall=tp/(tp+fn) if tp+fn else 0
        f1=2*precision*recall/(precision+recall) if precision+recall else 0
        cc=st.columns(3)
        cc[0].metric('Precision',f'{precision:.2f}')
        cc[1].metric('Recall',f'{recall:.2f}')
        cc[2].metric('F1',f'{f1:.2f}')
        st.caption(T('Precision: jaka część przewidzianych strachów była trafna. Recall: jaka część prawdziwych strachów została znaleziona. F1: równowaga obu miar.',
                     'Precision: share of predicted fear labels that were correct. Recall: share of actual fear labels found. F1: harmonic balance.'))
        c1,c2=st.columns([1.1,1])
        with c1:
            fig=go.Figure(go.Bar(x=[t[0] for t in scores],y=[t[1] for t in scores],marker_color=['#208e82' if x[1]>=threshold else '#b3c2c9' for x in scores]))
            fig.add_hline(y=threshold,line_dash='dash',line_color='#d66f54',annotation_text=T('Próg','Threshold'))
            fig.update_layout(height=250,yaxis_range=[0,1],yaxis_title=T('Wynik klasyfikatora','Classifier score'))
            st.plotly_chart(fig,use_container_width=True)
        with c2:
            st.caption(T('W kodzie poniżej możesz zmienić próg, by odtworzyć eksperyment.', 'You can edit the threshold in the code to repeat the experiment.'))
            st.code('''scores = [0.91, 0.78, 0.42, 0.65, 0.08, 0.55]
threshold = 0.50
labels = [score >= threshold for score in scores]
print(labels)''',language='python')
            st.markdown(T('**Eksperyment:** zwiększ próg z 0,50 do 0,80. Które wiadomości przestaną otrzymywać etykietę „strach”?',
                          '**Experiment:** raise the threshold from 0.50 to 0.80. Which messages lose the “fear” label?'))
        st.caption(T(
            '**ID** to numer przykładu. **Wynik modelu** to liczba porównywana z progiem. **Ludzka etykieta** to punkt odniesienia '
            'w symulacji. **Model przewidział strach** przy wyniku równym progowi lub wyższym.',
            '**ID** names the example. **Model score** is the number compared with the threshold. **Human label** is the reference '
            'in the simulation. The model predicts **fear** for any score at or above the threshold.'))
        st.text_area(T('Które etykiety znikają i dlaczego?', 'Which labels disappear and why?'),
                     key='m5_threshold_notes', height=95)
        worked_example(
            'Przy progu 0,50 model oznacza M1, M2, M4 i M6. Po zmianie na 0,80 zostaje tylko M1. '
            'Znikają więc **M2, M4 i M6**. Ubywa jeden fałszywy alarm (M4) i pojawiają się dwa dodatkowe przeoczenia (M2 i M6).',
            'At 0.50 the model flags M1, M2, M4 and M6. At 0.80 only M1 remains. '
            '**M2, M4 and M6** lose the label. That removes one false alarm (M4) and adds two misses (M2 and M6).', PL)
    with tabs[3]:
        st.markdown(T('### 🔍 Czy dwóch koderów się zgadza?', '### 🔍 Do two coders agree?'))
        st.write(T('Jaccard mierzy część wspólną dwóch zestawów etykiet. F1 może też porównywać te same zestawy, ale w praktyce zwykle stosujemy go do oceny klasyfikatora wobec etykiet odniesienia.',
                   'Jaccard measures overlap between label sets. F1 can compare the same sets, but is commonly used to evaluate a classifier against reference labels.'))
        options=['fear','gratitude','anger','joy']
        a=st.multiselect(T('Koder A wybrał','Coder A selected'),options,default=['fear','gratitude'],key='coder_a')
        b=st.multiselect(T('Koder B wybrał','Coder B selected'),options,default=['fear','anger'],key='coder_b')
        aa,bb=set(a),set(b)
        intersection=len(aa&bb);union=len(aa|bb)
        jac=intersection/union if union else None
        f1set=2*intersection/(len(aa)+len(bb)) if aa or bb else None
        l,r=st.columns(2)
        l.metric('Jaccard',f'{jac:.2f}' if jac is not None else '—')
        r.metric('F1 (zbiory / sets)',f'{f1set:.2f}' if f1set is not None else '—')
        st.write(T('Wspólne etykiety: ','Common labels: ')+(', '.join(sorted(aa&bb)) or '—'))
        st.write(T('Wszystkie różne etykiety: ','All unique labels: ')+(', '.join(sorted(aa|bb)) or '—'))
        if jac is None:st.info(T('Oba zbiory są puste — wynik 0/0 nie jest tu raportowany.', 'Both sets are empty, so 0/0 is left undefined.'))
        st.code('''A = {"fear", "gratitude"}
B = {"fear", "anger"}
jaccard = len(A & B) / len(A | B)
f1_sets = 2 * len(A & B) / (len(A) + len(B))
print(jaccard, f1_sets)  # 0.333..., 0.5''',language='python')
        st.caption(T('To ćwiczenie o podobieństwie etykiet, nie dowód, że kodowanie jest trafne.','Similarity of labels does not prove that the interpretation is valid.'))
        st.text_area(T('Które etykiety są wspólne i jak wpływają na wynik?', 'Which labels overlap, and how do they affect the scores?'),
                     key='m5_agreement_notes', height=95)
        worked_example(
            'Oboje koderzy zaznaczyli „fear”. To jedna wspólna etykieta z trzech różnych, więc Jaccard wynosi **1/3**. '
            'F1 dla zbiorów wynosi **2/4 = 0,50**, bo oboje koderzy wybrali po dwie etykiety, a wspólna jest jedna.',
            'Both coders picked “fear”. There is one shared label among three unique labels, so Jaccard is **1/3**. '
            'Set F1 is **2/4 = 0.50** because the coders selected two labels each and share one.', PL)
    if st.button(T('✅ Ukończ misję z sentymentu','✅ Complete the sentiment mission'),type='primary'):
        st.session_state['m5']=True
        st.success(T('Misja zaliczona! Możesz teraz napisać raport.', 'Mission complete! You can now write your report.'))

elif page==menu[10]:
    intro(6,'Twój pierwszy raport badawczy','Your first research report','Połącz obserwacje z sieci, interpretację tekstów i ograniczenia danych.','Combine network observations, text interpretation and data limitations.')
    G=graph(RS);mm=measure(G);vol=Counter(r['sender'] for r in RS)
    st.markdown(T('### Wybierz pytanie badawcze','### Choose a research question'))
    questions=[T('Kto koordynuje pomoc?','Who coordinates mutual aid?'),T('Jak zmienia się komunikacja w fazach kryzysu?','How does communication change over crisis phases?'),T('Dlaczego sama liczba wiadomości nie wystarcza do ustalenia lidera?','Why is message count not enough to identify a leader?')]
    q=st.selectbox(T('Pytanie','Question'),questions)
    st.write(T('**Podstawowe wyniki symulacji:**','**Basic simulation results:**'))
    c1,c2,c3=st.columns(3);c1.metric(T('Postacie','Actors'),len(PEOPLE));c2.metric(T('Wiadomości','Messages'),len(RS));c3.metric(T('Relacje','Links'),mm['links'])
    st.write(T('**Uwaga:** są to wyniki nowej fikcyjnej gry, nie wyniki z artykułu ani z oryginalnej grupy WhatsApp.','**Note:** these are results of the fictional game, not results from the paper or the original WhatsApp group.'))
    st.subheader(T('Dwie lektury do raportu', 'Two readings for the report'))
    st.write(T(
        'W raporcie oprzyj obserwacje na wynikach symulacji. W interpretacji odwołaj się do jednego wniosku '
        'z poniższych lektur i wyjaśnij, jak pomaga Ci zrozumieć wynik.',
        'Base your observations on the simulation results. In your interpretation, draw on one idea from '
        'the readings below and explain how it helps you understand the result.'))
    book_url = 'https://wuwr.eu/wp-content/uploads/2025/12/buraczewski-i-inni-bad-ai_ebook.pdf'
    st.markdown(T('#### 1. Berenika Dyczek — komunikacja podczas zagrożenia powodziowego',
                  '#### 1. Berenika Dyczek — communication during the flood threat'))
    st.markdown(T(
        '**Co badano?** Wiadomości z grupy WhatsApp utworzonej w celu organizowania pomocy podczas '
        'zagrożenia powodziowego we Wrocławiu w 2024 r. Autorka porównała wyniki analizy sentymentu '
        'za pomocą TextBlob i BERT-u oraz przyjrzała się funkcjom wypowiedzi, takim jak informowanie, '
        'mobilizowanie i koordynowanie działań.\n\n'
        '**Co pokazała analiza?** TextBlob przypisał etykietę neutralną 93,82% wiadomości. W analizie BERT-em '
        'odsetek wyniósł 18,4%, a najczęstszą z pięciu klas była „bardzo negatywna” (38,8%). '
        'Taka różnica pokazuje, jak wybór narzędzia i etykiet zmienia obraz tego samego czatu. '
        'Żeby porównać trafność, trzeba byłoby sprawdzić wyniki obu metod na tej samej próbce wiadomości '
        'ocenionych według wspólnych zasad. W części o liderach autorka uwzględniła aktywność, wydźwięk '
        'oraz funkcję i styl wypowiedzi. W raporcie możesz wykorzystać to podejście, sprawdzając, '
        'jakie zadania postać proponuje i jak reagują na to inni.',
        '**What was studied?** The messages came from a WhatsApp group set up to organise help during the '
        '2024 flood threat in Wrocław. Dyczek compared TextBlob and BERT sentiment results and looked at '
        'what messages did, such as informing people, mobilising volunteers and coordinating action.\n\n'
        '**What did the analysis show?** TextBlob labelled 93.82% of messages neutral. With BERT, 18.4% were '
        'neutral and “very negative” was the most frequent of five categories (38.8%). This shows how the '
        'tool and its label set shape the picture of the same chat. Comparing accuracy would require '
        'checking both methods on the same set of messages assessed using common criteria. To identify '
        'leaders, the chapter combined activity, sentiment and the function and style of messages. In your '
        'report, you can use that approach by looking at the tasks a character proposes and how others respond.'))
    st.caption(T(
        f'B. Dyczek (2025), *Analiza sentymentu w sytuacjach kryzysowych. Wykorzystanie AI do badania dynamiki '
        f'komunikacji w grupach WhatsApp w czasie kryzysu*. W: *Bad AI. Nauka w erze sztucznej inteligencji*, '
        f's. 141–166. [Przeczytaj rozdział w e-booku wydawcy]({book_url}#page=141).',
        f'B. Dyczek (2025), *Analiza sentymentu w sytuacjach kryzysowych. Wykorzystanie AI do badania dynamiki '
        f'komunikacji w grupach WhatsApp w czasie kryzysu*. In *Bad AI. Nauka w erze sztucznej inteligencji*, '
        f'pp. 141–166. [Read the chapter in the publisher’s ebook (Polish)]({book_url}#page=141).'))
    st.markdown(T('#### 2. Paweł Rychlikowski — jak modele językowe wykorzystują kontekst',
                  '#### 2. Paweł Rychlikowski — how language models use context'))
    st.markdown(T(
        'Rozdział wyjaśnia dwie metody uczenia modeli językowych. Model autoregresywny przewiduje kolejny '
        'fragment tekstu na podstawie tego, co już przeczytał. Model maskowany uczy się uzupełniać lukę, '
        'korzystając ze słów przed nią i po niej. Rychlikowski pokazuje też, że modele wytrenowane w ten sposób '
        'można przystosować do zadań takich jak klasyfikacja całych tekstów.\n\n'
        '**Jak wykorzystać to w raporcie?** Przeczytaj fragment „Maskowany model językowy” (s. 127–128). '
        'Zastanów się, jak interpretacja krótkiej odpowiedzi na czacie zmieni się po przeczytaniu wcześniejszej '
        'wiadomości. Model może korzystać z tych słów, które znajdą się w podanym mu tekście. Jeżeli analizujesz '
        'wiadomości osobno, wcześniejsze wpisy pozostają poza tym kontekstem.',
        'The chapter explains two ways to train language models. An autoregressive model predicts the next '
        'piece of text from what it has already read. A masked model learns to fill a gap using the words '
        'on both sides. Rychlikowski also explains how models trained this way can be adapted to tasks '
        'such as classifying whole texts.\n\n'
        '**How can you use it in the report?** Read “Maskowany model językowy” (pp. 127–128). Consider how '
        'reading the previous message could change the interpretation of a short chat reply. A model can '
        'use the words supplied as input. When messages are analysed individually, earlier posts fall '
        'outside that context.'))
    st.caption(T(
        f'P. Rychlikowski (2025), *O modelach językowych i ich zastosowaniach*. W: *Bad AI. Nauka w erze '
        f'sztucznej inteligencji*, s. 123–140. [Przeczytaj rozdział w e-booku wydawcy]({book_url}#page=123).',
        f'P. Rychlikowski (2025), *O modelach językowych i ich zastosowaniach*. In *Bad AI. Nauka w erze '
        f'sztucznej inteligencji*, pp. 123–140. [Read the chapter in the publisher’s ebook (Polish)]({book_url}#page=123).'))
    a=st.text_area(T('1. Jakie są Twoje obserwacje?','1. What do you observe?'),height=100,placeholder=T('Zapisz 2–3 zdania, np. na podstawie grafu.','Write 2–3 sentences grounded in the network.'))
    b=st.text_area(T('2. Jak wyjaśnisz wynik socjologicznie?','2. How do you interpret the result sociologically?'),height=100,placeholder=T('Współpraca, normy, zaufanie, wsparcie...','Cooperation, norms, trust, support...'))
    c=st.text_area(T('3. Jakie są ograniczenia?','3. What are the limitations?'),height=100,placeholder=T('Symulowane dane, definicja relacji, brak wiedzy o zachowaniach offline...','Synthetic data, tie definition, missing offline behaviour...'))
    worked_example(
        '**Obserwacja.** W fazie działań widać 10 połączeń skierowanych, a w przygotowaniach 7. '
        '**Interpretacja.** W fazie działań w wymianę wiadomości adresowanych do konkretnych osób włączyło się więcej '
        'postaci, co może wskazywać na szerszą koordynację. Za Dyczek (2025, s. 158–159) sprawdziłabym także, '
        'czy wiadomości zawierają prośby o pomoc lub ustalenia dotyczące zadań. **Ograniczenie.** To symulacja czatu. '
        'Żeby sprawdzić, czy zorganizowano więcej pomocy poza czatem, potrzebne byłyby dane o działaniach mieszkańców.',
        '**Observation.** There were 10 directed links during response and 7 during preparation. '
        '**Interpretation.** More characters took part in person-to-person contact during response, suggesting wider coordination. '
        'Following Dyczek (2025, pp. 158–159), I would check for requests for help and messages assigning tasks. '
        '**Limitation.** The chat is simulated. Evidence about residents’ actions would be needed to see whether more help was organised offline.', PL)
    if st.button(T('Sprawdź kompletność raportu','Check report completeness'),type='primary'):
        if all(len(x.strip())>=30 for x in [a,b,c]):
            st.success(T('Raport ma wszystkie trzy części. Sprawdź jeszcze, czy nie mylisz wyników symulacji z autentycznymi wynikami badania.','All three parts are present. Check that you do not confuse simulated results with real research findings.'))
            st.session_state['m6']=True
        else:st.warning(T('Dodaj po 2–3 zdania do każdej części.','Write 2–3 sentences for every section.'))
    report=f'''# Flood Crisis Lab — {T('raport','research report')}\n\n{T('Pytanie','Question')}: {q}\n\n## {T('Obserwacje','Observations')}\n{a}\n\n## {T('Interpretacja','Interpretation')}\n{b}\n\n## {T('Ograniczenia','Limitations')}\n{c}\n\nSynthetic classroom data; no personal records included.\n'''
    st.download_button(T('⬇ Pobierz swój raport (.md)','⬇ Download your report (.md)'),report.encode('utf-8'),file_name='flood_crisis_lab_report.md',mime='text/markdown')

st.divider()
with st.expander(T('📚 Metoda, źródła i etyka danych','📚 Method, sources and data ethics')):
    st.markdown(T('''**Inspiracja naukowa:** B. Dyczek, „Analiza sentymentu w sytuacjach kryzysowych. Wykorzystanie AI do badania dynamiki komunikacji w grupach WhatsApp w czasie kryzysu”, w: *Bad AI. Nauka w erze sztucznej inteligencji*, Wydawnictwo UWr, 2025, s. 141–166.\n\n**Program studiów:** Uchwała Senatu UWr nr 123/2025, *Data and Society*, moduł „Wprowadzenie do data science i społeczeństwa”, efekty K_W02, K_W05, K_U03, K_U05, K_K02.\n\n**Metoda:** wiadomości, postacie, relacje i ich miary w grze są symulacją. Relacja to **jawne skierowanie wiadomości do postaci**, nie faktyczna znajomość, sympatia ani zaufanie. Informacji o więziach poza czatem nie ma.\n\n**Prywatność:** zapis WhatsApp, nazwiska, numery telefonów i dosłowne prywatne wiadomości nie są częścią tej aplikacji. Nie przesyłaj prawdziwych danych osobowych do publicznego ćwiczenia.''','''**Academic inspiration:** B. Dyczek, “Analiza sentymentu w sytuacjach kryzysowych. Wykorzystanie AI do badania dynamiki komunikacji w grupach WhatsApp w czasie kryzysu”, in *Bad AI. Nauka w erze sztucznej inteligencji*, University of Wrocław Press, 2025, pp. 141–166.\n\n**Curriculum:** University of Wrocław Senate Resolution 123/2025, *Data and Society*, Introduction to Data Science and Society module, outcomes K_W02, K_W05, K_U03, K_U05, K_K02.\n\n**Method:** all game messages, actors, links and network measurements are simulated. A tie means an **explicit directed message** in the synthetic story, not real friendship, trust or offline interaction.\n\n**Privacy:** the original WhatsApp export, identities, phone numbers and private verbatim messages are not included. Do not upload personal information into a public classroom exercise.'''))
    st.download_button(T('⬇ Pobierz przykładowe dane CSV','⬇ Download sample data CSV'),csv_bytes(RS,'pl' if PL else 'en'),file_name='synthetic_flood_messages.csv',mime='text/csv')
