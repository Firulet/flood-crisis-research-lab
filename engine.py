"""Pure-Python, privacy-safe synthetic crisis communication teaching dataset.
No raw WhatsApp content or participant identifiers are stored.
"""
from collections import Counter
from dataclasses import dataclass
import csv
import io
import networkx as nx

PEOPLE = {
    'A': ('Crisis coordinator', 'Koordynatorka kryzysowa'),
    'B': ('Logistics volunteer', 'Wolontariusz logistyczny'),
    'C': ('Local resident', 'Mieszkanka osiedla'),
    'D': ('School volunteer', 'Wolontariuszka szkolna'),
    'E': ('Patrol volunteer', 'Wolontariusz patrolu'),
    'F': ('Information verifier', 'Osoba weryfikująca informacje'),
    'G': ('Concerned resident', 'Zaniepokojona mieszkanka'),
    'H': ('Transport helper', 'Osoba organizująca transport'),
    'I': ('New volunteer', 'Nowy wolontariusz'),
    'J': ('Local organizer', 'Lokalny organizator'),
    'K': ('Remote resident', 'Mieszkanka poza osiedlem'),
    'L': ('Community supporter', 'Osoba wspierająca grupę'),
}
# All entries are newly composed classroom scenarios. 'to' indicates an explicit
# addressed or replied-to target in the SYNTHETIC exercise, not an observed tie.
MESSAGES = [
 (1,'Preparation','A',None,'We need volunteers to prepare sandbags near the school.','Potrzebujemy osób do przygotowania worków z piaskiem przy szkole.','mobilization','concern'),
 (2,'Preparation','B','A','I can bring a wheelbarrow and help with transport.','Mogę przywieźć taczkę i pomóc w transporcie.','offer','positive'),
 (3,'Preparation','C','A','Where exactly should we meet?','Gdzie dokładnie mamy się spotkać?','question','neutral'),
 (4,'Preparation','A','C','Please meet at the school entrance at six.','Spotkajmy się o szóstej przy wejściu do szkoły.','instruction','neutral'),
 (5,'Preparation','D','A','Three of us are on our way.','Trzy osoby już do Was jadą.','offer','positive'),
 (6,'Preparation','H','B','I have a car. Do you still need a driver?','Mam samochód. Czy nadal potrzebujecie kierowcy?','offer','neutral'),
 (7,'Preparation','B','H','Yes, please help us move the bags.','Tak, proszę, pomóż przewieźć worki.','instruction','neutral'),
 (8,'Preparation','L','D','Thank you for helping everyone!','Dziękuję za Waszą pomoc!','support','positive'),
 (9,'Warning','G',None,'I am worried about the water level tonight.','Martwię się dzisiejszym poziomem wody.','concern','negative'),
 (10,'Warning','F','G','Let us check the official updates before sharing this.','Sprawdźmy oficjalne komunikaty, zanim to udostępnimy.','verification','neutral'),
 (11,'Warning','A',None,'We are organizing a night patrol. Who can join?','Organizujemy nocny patrol. Kto może dołączyć?','mobilization','concern'),
 (12,'Warning','E','A','I can take the first patrol shift.','Mogę wziąć pierwszą zmianę patrolu.','offer','positive'),
 (13,'Warning','J','A','I will prepare a simple shift schedule.','Przygotuję prosty grafik zmian.','coordination','neutral'),
 (14,'Warning','K','F','Is this information confirmed? I am away from home.','Czy ta informacja jest potwierdzona? Nie ma mnie w domu.','question','concern'),
 (15,'Warning','F','K','Not yet; I will look for a reliable source.','Jeszcze nie; poszukam wiarygodnego źródła.','verification','neutral'),
 (16,'Warning','C','J','Can someone tell us when to expect the next update?','Czy ktoś może powiedzieć, kiedy będzie kolejna aktualizacja?','question','concern'),
 (17,'Warning','J','C','We will share an update every two hours.','Będziemy przekazywać informacje co dwie godziny.','coordination','neutral'),
 (18,'Response','A',None,'The volunteers have done great work. Let us check the next area.','Wolontariusze wykonali świetną pracę. Sprawdźmy kolejny teren.','mobilization','positive'),
 (19,'Response','B','A','We need one more vehicle for supplies.','Potrzebujemy jeszcze jednego pojazdu do transportu.','request','neutral'),
 (20,'Response','H','B','I can make another trip.','Mogę zrobić jeszcze jeden kurs.','offer','positive'),
 (21,'Response','D','B','The school entrance is now protected.','Wejście do szkoły jest już zabezpieczone.','report','neutral'),
 (22,'Response','E','J','Patrol completed; no new problem spotted.','Patrol zakończony; nie zauważyliśmy nowego problemu.','report','neutral'),
 (23,'Response','G','E','Thank you, that makes me feel safer.','Dziękuję, czuję się dzięki temu bezpieczniej.','support','positive'),
 (24,'Response','L','G','It is understandable to feel worried. We can help.','To zrozumiałe, że się martwisz. Możemy pomóc.','support','positive'),
 (25,'Response','I','A','I am new here. What can I do?','Jestem tu nowy. W czym mogę pomóc?','question','neutral'),
 (26,'Response','A','I','Please contact the transport group.','Skontaktuj się proszę z grupą transportową.','instruction','neutral'),
 (27,'Response','I','H','I can help with loading the van.','Mogę pomóc przy załadunku samochodu.','offer','positive'),
 (28,'Response','F','A','A circulating warning is not confirmed by the official source.','Krążące ostrzeżenie nie zostało potwierdzone w oficjalnym źródle.','verification','concern'),
 (29,'Recovery','J',None,'We should summarize what worked well.','Powinniśmy podsumować, co dobrze zadziałało.','coordination','neutral'),
 (30,'Recovery','C','J','The regular updates helped me stay calm.','Regularne aktualizacje pomogły mi zachować spokój.','support','positive'),
 (31,'Recovery','D','A','Thank you to everyone who helped protect the school.','Dziękuję wszystkim za pomoc w zabezpieczeniu szkoły.','support','positive'),
 (32,'Recovery','K','F','The verified information was very useful.','Zweryfikowane informacje były bardzo przydatne.','support','positive'),
 (33,'Recovery','L','A','We should keep this support network active.','Powinniśmy utrzymać tę sieć wzajemnej pomocy.','support','positive'),
 (34,'Recovery','A','L','Yes. Let us plan a neighborhood meeting.','Tak. Zaplanujmy spotkanie sąsiedzkie.','coordination','positive'),
]
PHASES=['Preparation','Warning','Response','Recovery']
PHASES_PL={'Preparation':'Przygotowanie','Warning':'Zagrożenie','Response':'Działania','Recovery':'Po kryzysie'}


def records():
    return [dict(id=i,phase=p,sender=s,target=t,text_en=en,text_pl=pl,role=r,emotion=e)
            for i,p,s,t,en,pl,r,e in MESSAGES]


def graph(rows, rule='explicit'):
    """Directed actor-to-actor ties from explicit simulated addresses/replies only."""
    G=nx.DiGraph()
    G.add_nodes_from(PEOPLE)
    for r in rows:
        if r['target'] and r['sender'] != r['target']:
            if G.has_edge(r['sender'],r['target']):
                G[r['sender']][r['target']]['weight'] += 1
            else:
                G.add_edge(r['sender'],r['target'],weight=1)
    return G


def measure(G):
    active = [n for n in G.nodes if G.degree(n)>0]
    H=G.subgraph(active).copy()
    deg=dict(H.degree())
    bet=nx.betweenness_centrality(H) if len(H)>2 else {n:0 for n in H}
    return {'participants':len(active),'links':H.number_of_edges(),'density':nx.density(H) if len(H)>1 else 0,
            'degree':deg,'betweenness':bet}


def filter_messages(phase='All',role='All'):
    return [r for r in records() if (phase=='All' or r['phase']==phase) and (role=='All' or r['role']==role)]


def csv_bytes(rows, language='en'):
    buf=io.StringIO()
    fields=['id','phase','sender','target','role','emotion',f'text_{language}']
    w=csv.DictWriter(buf,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
    return buf.getvalue().encode('utf-8-sig')


def scenario_score(choices):
    # Interpretive feedback, not validated psychometric scale.
    return sum(int(choices.get(k)==v) for k,v in {'source':'verify','support':'support','network':'caution'}.items())
