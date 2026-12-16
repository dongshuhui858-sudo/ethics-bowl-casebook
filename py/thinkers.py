"""The thinkers the Casebook knows: who they were, their school, their key idea, when it helps, and
who shaped whom (INFLUENCES, the lines of the Thinkers page's network).

The cases' own sides name a thinker in 'who' (for example 'Locke'). find(who) matches that name, or a
name the AI helper wrote ('John Stuart Mill'), to one entry here. Quotes for the thinkers in the cases
come from the cases themselves; thinkers that no case uses yet carry their own quotes below.
Every quote here was checked against its source before it was added.
"""
import re

# The schools, roughly in order of time. 'colour' is (light, dark).
SCHOOLS = [
    ("greek", "Ancient Greek", "What is a good life, and what makes a good city?", ("#2a7f62", "#4cc99a")),
    ("faith", "Faith and natural law", "What can reason, alongside faith, tell us we owe each other?", ("#8a6d1f", "#e0b84a")),
    ("contract", "Social contract", "What rules would free people agree to live under?", ("#0071e3", "#2997ff")),
    ("enlight", "Enlightenment ethics", "Does morality come from feeling or from reason?", ("#5e5ce6", "#8e8cff")),
    ("utility", "Utilitarianism", "Which choice does the most good for everyone affected?", ("#c25400", "#ff9f0a")),
    ("tradition", "Tradition and community", "What do we owe the communities and customs that made us?", ("#7a5c3e", "#c8a27c")),
    ("marx", "Hegel and Marxism", "How do conflicts in society move history, and who gains from the way things are?", ("#c4314b", "#ff6b81")),
    ("frankfurt", "Frankfurt School", "How do modern society and its culture keep people from being free?", ("#a2378f", "#e070cc")),
    ("existential", "Existentialism", "With no fixed human nature, how do we take responsibility for what we become?", ("#3a3a3c", "#c7c7cc")),
    ("political", "Modern political thought", "What does a free and fair society need from its citizens and institutions?", ("#00748a", "#40c8e0")),
    ("post", "Post-structuralism", "How does power shape what counts as normal, true or natural?", ("#6b7f00", "#b5d334")),
]
SCHOOL = {s[0]: {"id": s[0], "name": s[1], "question": s[2], "colour": s[3]} for s in SCHOOLS}


def T(short, name, born, died, school, work, year, idea, use, quotes=()):
    return {"short": short, "name": name, "born": born, "died": died, "school": school, "work": work,
            "year": year, "idea": idea, "use": use, "quotes": [{"text": q, "source": s} for q, s in quotes]}


THINKERS = [
    T("Plato", "Plato", -428, -348, "greek", "Republic", -375,
      "Justice is each part of the soul, and of the city, doing its proper work under the rule of reason and "
      "knowledge of the good.",
      "Who should decide: experts or the many? Can doing wrong ever really benefit you?"),
    T("Aristotle", "Aristotle", -384, -322, "greek", "Nicomachean Ethics", -340,
      "A good life is a life of virtue: settled habits of acting well, found between too much and too little, "
      "lived with others in a community.",
      "Questions about character, what a role or practice is for, and what a good community needs."),
    T("Aquinas", "Thomas Aquinas", 1225, 1274, "faith", "Summa Theologiae", 1270,
      "Natural law: reason can see the basic goods built into human nature, and a human law that goes against "
      "them is not truly law.",
      "Unjust laws, conscience, and acts with both a good and a bad effect (double effect)."),
    T("Pascal", "Blaise Pascal", 1623, 1662, "faith", "Pensées", 1670,
      "Reason has limits: the heart knows things reason cannot, and when we cannot be certain we still have to "
      "wager.",
      "Decisions under deep uncertainty, and what we stake on a choice we cannot prove."),
    T("Hobbes", "Thomas Hobbes", 1588, 1679, "contract", "Leviathan", 1651,
      "Without a common power to keep order, life is a war of all against all, so people agree to obey a "
      "sovereign that keeps the peace.",
      "Security against freedom, and why anyone should accept authority at all."),
    T("Locke", "John Locke", 1632, 1704, "contract", "Second Treatise of Government", 1689,
      "People have natural rights to life, liberty and property, and a government is legitimate only by "
      "their consent.",
      "Consent, property, self-government and the limits of what a state may do."),
    T("Rousseau", "Jean-Jacques Rousseau", 1712, 1778, "contract", "The Social Contract", 1762,
      "Legitimate laws express the general will of free and equal citizens, not the private interests of "
      "the powerful.",
      "Democracy, the common good against private interest, and inequality."),
    T("Madison", "James Madison", 1751, 1836, "contract", "The Federalist No. 10", 1787,
      "Factions are unavoidable in a free society, so government must be built to control their effects, "
      "with ambition set to check ambition.",
      "Majority rule, protecting minorities, and checks and balances."),
    T("Hume", "David Hume", 1711, 1776, "enlight", "An Enquiry Concerning the Principles of Morals", 1751,
      "Moral judgements come more from feeling, sympathy and useful custom than from pure reason.",
      "Whether a rule is only a convention, and how sympathy and usefulness shape what we approve of."),
    T("Kant", "Immanuel Kant", 1724, 1804, "enlight", "Groundwork of the Metaphysics of Morals", 1785,
      "Act only on rules you could will everyone to follow, and treat people never merely as a means but "
      "always also as ends in themselves.",
      "Honesty, consent, using people, and duties that hold whatever the results."),
    T("Bentham", "Jeremy Bentham", 1748, 1832, "utility", "An Introduction to the Principles of Morals and Legislation", 1789,
      "The right act is the one that produces the greatest happiness; pleasure and pain are what count, and "
      "each person counts for one.",
      "Weighing costs and benefits, including the suffering of animals."),
    T("Mill", "John Stuart Mill", 1806, 1873, "utility", "On Liberty", 1859,
      "Do what brings the most happiness, counting higher pleasures as worth more; and limit someone's "
      "liberty only to prevent harm to others.",
      "The harm principle, free speech, paternalism, and weighing consequences."),
    T("Singer", "Peter Singer", 1946, None, "utility", "Famine, Affluence, and Morality", 1972,
      "Equal interests deserve equal consideration, whoever has them, including animals and strangers far away.",
      "Animals, global poverty, and how much we are obliged to give."),
    T("Burke", "Edmund Burke", 1729, 1797, "tradition", "Reflections on the Revolution in France", 1790,
      "Society is a partnership between the dead, the living and those not yet born, so change should be "
      "careful and respect what has been inherited.",
      "Tradition, sudden reform, and duties to past and future generations."),
    T("Sandel", "Michael Sandel", 1953, None, "tradition", "The Case against Perfection", 2007,
      "Justice cannot stay neutral about the good life; markets and technology can change the meaning of the "
      "things they touch.",
      "Markets in schools, bodies, sport or civic life, enhancement, and community."),
    T("Hegel", "G. W. F. Hegel", 1770, 1831, "marx", "Elements of the Philosophy of Right", 1820,
      "Freedom grows through history as people come to recognise one another, and ideas develop by working "
      "through their own conflicts.",
      "Building a dialectical view when each side holds part of the truth."),
    T("Marx", "Karl Marx", 1818, 1883, "marx", "The Communist Manifesto (with Engels)", 1848,
      "History is shaped by struggles between classes over who owns and controls production, and capitalism "
      "alienates workers from their work and from each other.",
      "Work, wealth and ownership, and whose interests a system really serves.",
      [("The philosophers have only interpreted the world, in various ways; the point, however, is to change it.",
        "Theses on Feuerbach, XI"),
       ("It is not the consciousness of men that determines their being, but, on the contrary, their social "
        "being that determines their consciousness.",
        "A Contribution to the Critique of Political Economy, Preface")]),
    T("Gramsci", "Antonio Gramsci", 1891, 1937, "marx", "Prison Notebooks", 1932,
      "The ruling class rules not only by force but by hegemony: making its own view of the world feel like "
      "common sense.",
      "How media, schools and culture shape what people accept as normal.",
      [("The crisis consists precisely in the fact that the old is dying and the new cannot be born; in this "
        "interregnum a great variety of morbid symptoms appear.",
        "Selections from the Prison Notebooks, \"Wave of Materialism\" and \"Crisis of Authority\"")]),
    T("Horkheimer", "Max Horkheimer", 1895, 1973, "frankfurt", "Dialectic of Enlightenment (with Adorno)", 1947,
      "Critical theory should not only describe society but help free people from what holds them down; "
      "reason itself can become a tool of control.",
      "When progress, efficiency or technology turn against the people they were meant to serve.",
      [("Enlightenment, understood in the widest sense as the advance of thought, has always aimed at "
        "liberating human beings from fear and installing them as masters. Yet the wholly enlightened earth is "
        "radiant with triumphant calamity.",
        "Dialectic of Enlightenment (with Adorno), \"The Concept of Enlightenment\"")]),
    T("Benjamin", "Walter Benjamin", 1892, 1940, "frankfurt", "Theses on the Philosophy of History", 1940,
      "History is usually told by the winners; every achievement of culture also carries the suffering of the "
      "people it was built on.",
      "Monuments, memory, and whose story a history tells.",
      [("There is no document of civilization which is not at the same time a document of barbarism.",
        "Theses on the Philosophy of History, VII (trans. Zohn)")]),
    T("Adorno", "Theodor W. Adorno", 1903, 1969, "frankfurt", "Minima Moralia", 1951,
      "In a society that is wrong as a whole, no private life can be fully right, and mass culture trains "
      "people to conform.",
      "The culture industry, conformity, and the limits of personal fixes for social problems.",
      [("Wrong life cannot be lived rightly.", "Minima Moralia, §18 (trans. Jephcott)")]),
    T("Marcuse", "Herbert Marcuse", 1898, 1979, "frankfurt", "One-Dimensional Man", 1964,
      "Consumer society creates false needs and absorbs protest, so people feel free while their real choices "
      "shrink.",
      "Technology, advertising, and comfort that hides a lack of freedom.",
      [("A comfortable, smooth, reasonable, democratic unfreedom prevails in advanced industrial civilization, "
        "a token of technical progress.",
        "One-Dimensional Man, ch. 1")]),
    T("Habermas", "Jürgen Habermas", 1929, None, "frankfurt", "Moral Consciousness and Communicative Action", 1983,
      "A rule is valid only if everyone affected could agree to it in a fair discussion, free of force, where "
      "only the better argument counts.",
      "Fair public debate, the say of everyone affected, and deliberative democracy.",
      [("Only those norms can claim to be valid that meet (or could meet) with the approval of all affected in "
        "their capacity as participants in a practical discourse.",
        "Moral Consciousness and Communicative Action, \"Discourse Ethics\"")]),
    T("Nietzsche", "Friedrich Nietzsche", 1844, 1900, "existential", "On the Genealogy of Morality", 1887,
      "Much of ordinary morality began as a weapon of the weak against the strong; we should ask where our "
      "values come from and create our own.",
      "When a 'moral' rule may hide resentment or control, and questions of authenticity."),
    T("Sartre", "Jean-Paul Sartre", 1905, 1980, "existential", "Existentialism Is a Humanism", 1946,
      "Existence comes before essence: there is no fixed human nature, so we are wholly responsible for what "
      "we make of ourselves.",
      "Personal responsibility, excuses, and choosing under pressure.",
      [("Man is condemned to be free. Condemned, because he did not create himself, yet is nevertheless at "
        "liberty, and from the moment that he is thrown into this world he is responsible for everything he does.",
        "Existentialism Is a Humanism")]),
    T("Beauvoir", "Simone de Beauvoir", 1908, 1986, "existential", "The Second Sex", 1949,
      "Society has made woman 'the Other'; gender roles are made by society rather than fixed by nature, and "
      "my freedom depends on the freedom of others.",
      "Gender roles, oppression, and how society shapes who we become.",
      [("One is not born, but rather becomes, a woman.", "The Second Sex, Book II, \"Childhood\" (trans. Parshley)")]),
    T("Dewey", "John Dewey", 1859, 1952, "political", "Democracy and Education", 1916,
      "Ideas are tools to be tested in experience, and democracy is a way of life built on shared inquiry and "
      "education.",
      "Schools, solving public problems together, and judging policies by how they work in practice."),
    T("Arendt", "Hannah Arendt", 1906, 1975, "political", "Eichmann in Jerusalem", 1963,
      "Terrible evil can be done by ordinary people who stop thinking and simply do their jobs; politics needs "
      "citizens who judge and act together.",
      "Obedience, bureaucracy, and the duty to think for yourself.",
      [("The trouble with Eichmann was precisely that so many were like him, and that the many were neither "
        "perverted nor sadistic, that they were, and still are, terribly and terrifyingly normal.",
        "Eichmann in Jerusalem, Epilogue")]),
    T("Rawls", "John Rawls", 1921, 2002, "political", "A Theory of Justice", 1971,
      "Fair principles are the ones we would choose behind a veil of ignorance, and inequalities are just only "
      "if they benefit the least advantaged.",
      "Fair shares, equal opportunity, and designing institutions."),
    T("Nozick", "Robert Nozick", 1938, 2002, "political", "Anarchy, State, and Utopia", 1974,
      "People have rights the state may not override, and a distribution is just if it came about through "
      "fair acquisition and free exchange.",
      "Taxes, property, and the limits of redistribution."),
    T("Foucault", "Michel Foucault", 1926, 1984, "post", "Discipline and Punish", 1975,
      "Power works everywhere in everyday institutions, such as prisons, schools and hospitals, shaping what "
      "counts as normal by watching, measuring and ranking people.",
      "Surveillance, data, tests and grades, and who decides what is normal.",
      [("Is it surprising that prisons resemble factories, schools, barracks, hospitals, which all resemble "
        "prisons?", "Discipline and Punish, Part III, ch. 3, \"Panopticism\""),
       ("Where there is power, there is resistance.", "The History of Sexuality, Vol. 1, Part Four, ch. 2")]),
    T("Butler", "Judith Butler", 1956, None, "post", "Gender Trouble", 1990,
      "Gender is not something we simply have but something we keep doing; repeated acts make it look natural.",
      "Gender, identity, and the norms that decide who is recognised.",
      [("There is no gender identity behind the expressions of gender; that identity is performatively "
        "constituted by the very \"expressions\" that are said to be its results.",
        "Gender Trouble, ch. 1")]),
]
BY_SHORT = {t["short"]: t for t in THINKERS}
for _t in THINKERS:
    _t["key"] = _t["short"].lower()


def _words(s):
    return re.sub(r"[^a-z ]+", " ", str(s).lower().replace("ü", "u")).split()


def find(who):
    """The thinker a side's 'who' names: 'Locke', 'John Locke' or 'J. S. Mill'. None if we do not know them.
    When a name mentions two thinkers ('Horkheimer and Adorno'), the first one named wins."""
    words = _words(who)
    best = None
    for t in THINKERS:
        k = _words(t["short"])[-1]
        if k in words:
            at = words.index(k)
            if best is None or at < best[0]:
                best = (at, t)
    return best[1] if best else None


def years(t):
    def y(n):
        return f"{-n} BC" if n < 0 else str(n)
    if t["died"] is None:
        return f"born {y(t['born'])}"
    return f"{y(t['born'])} to {y(t['died'])}"


def year_label(n):
    return f"{-n} BC" if n < 0 else str(n)


def colour_css(school_id):
    light, dark = SCHOOL[school_id]["colour"]
    return f"light-dark({light}, {dark})"


ERAS = [(-10000, 500, "Ancient"), (500, 1500, "Medieval"), (1500, 1800, "Early modern"),
        (1800, 1900, "19th century"), (1900, 10000, "20th century to now")]


def era_of(year):
    for a, b, name in ERAS:
        if a <= year < b:
            return name
    return ""


def in_order():
    return sorted(THINKERS, key=lambda t: t["year"])


# ---------- who shaped whom: the lines of the Thinkers page's network ----------

# (from, to, kind, note). kind: "built" (the later thinker built on the earlier one), "against" (the later
# thinker argued against the earlier one) or "with" (they worked together). Every line runs forward in
# time. Each note is standard history of philosophy, and names both thinkers so it reads from either card.
_RAWLS = "Rawls set out to carry the social contract of Locke, Rousseau and Kant to a higher level of abstraction."
INFLUENCES = [
    ("plato", "aristotle", "built", "Aristotle studied at Plato's Academy for twenty years, then rejected his theory of Forms."),
    ("aristotle", "aquinas", "built", "Aquinas called Aristotle simply “the Philosopher” and joined his ethics to Christian faith."),
    ("aristotle", "arendt", "built", "Arendt's idea of politics as action among equals goes back to Aristotle and the Greek city."),
    ("aristotle", "sandel", "built", "Sandel uses Aristotle's idea that what is just depends on the purpose of a thing."),
    ("plato", "nietzsche", "against", "Nietzsche attacked Platonism, the belief in a truer world behind this one, and called "
                                      "Christianity “Platonism for the people”."),
    ("pascal", "nietzsche", "against", "Nietzsche admired Pascal but saw him as a victim of Christianity, and rejected his answer."),
    ("hobbes", "locke", "built", "Locke took up Hobbes's social contract but gave people natural rights that limit any government."),
    ("hobbes", "rousseau", "against", "Rousseau argued that Hobbes read the vices of society back into the state of nature."),
    ("locke", "rousseau", "built", "Rousseau recast the social contract of Hobbes and Locke around the general will."),
    ("locke", "hume", "built", "Hume built on Locke's empiricism: every idea comes from experience."),
    ("locke", "madison", "built", "Locke's natural rights and government by consent run through Madison and the other founders."),
    ("hume", "madison", "built", "Historians trace Federalist No. 10's case for a large republic to Hume's essay "
                                 "“Idea of a Perfect Commonwealth”."),
    ("hume", "kant", "against", "Kant said Hume first interrupted his “dogmatic slumber”, and wrote to answer him."),
    ("rousseau", "kant", "built", "Kant credited Rousseau with teaching him to honour ordinary people; Rousseau's law we give "
                                  "ourselves shapes Kant's autonomy."),
    ("hume", "bentham", "built", "Bentham said reading Hume on virtue and utility made the scales fall from his eyes."),
    ("rousseau", "burke", "against", "Burke attacked Rousseau as the philosopher of the French Revolution's abstract rights."),
    ("kant", "hegel", "built", "Hegel built his system out of Kant's, and criticized Kant's ethics as empty and formal."),
    ("bentham", "mill", "built", "Mill was raised a utilitarian by his father and Bentham, then widened it with higher and lower pleasures."),
    ("bentham", "singer", "built", "Singer's Animal Liberation starts from Bentham's question about animals: can they suffer?"),
    ("hegel", "marx", "built", "Marx said he found Hegel's dialectic standing on its head and turned it right way up, in material life."),
    ("hegel", "dewey", "built", "Dewey began as a Hegelian and said Hegel left a permanent deposit in his thinking."),
    ("hegel", "sartre", "built", "Sartre's Being and Nothingness reworks Hegel's struggle for recognition between self and other."),
    ("hegel", "beauvoir", "built", "Beauvoir's The Second Sex uses Hegel's master and slave to explain how woman is made the Other."),
    ("hegel", "marcuse", "built", "Marcuse's Reason and Revolution reads Hegel as a source of critical social theory."),
    ("marx", "gramsci", "built", "Gramsci, a Marxist, asked why workers consent to the rule of others, and answered with hegemony."),
    ("marx", "benjamin", "built", "Benjamin turned to Marx's historical materialism in his last essays."),
    ("marx", "horkheimer", "built", "Horkheimer's critical theory began as Marxist social research at the Frankfurt Institute."),
    ("marx", "marcuse", "built", "Marcuse joined Marx with Freud to criticize advanced industrial society."),
    ("marx", "sartre", "built", "Sartre called Marxism the philosophy of his time, one that could not be gone beyond."),
    ("benjamin", "adorno", "built", "Benjamin's friendship and essays shaped Adorno's early work."),
    ("horkheimer", "adorno", "with", "Horkheimer and Adorno wrote Dialectic of Enlightenment together and led the Frankfurt Institute."),
    ("sartre", "beauvoir", "with", "Sartre and Beauvoir were partners for fifty years and shaped each other's existentialism."),
    ("kant", "arendt", "built", "Arendt's late lectures find a political philosophy in Kant's account of judgment."),
    ("locke", "rawls", "built", _RAWLS),
    ("rousseau", "rawls", "built", _RAWLS),
    ("kant", "rawls", "built", _RAWLS),
    ("mill", "rawls", "against", "Rawls wrote A Theory of Justice as an alternative to the utilitarianism of Bentham, Mill and Sidgwick."),
    ("locke", "nozick", "built", "Nozick starts from Lockean natural rights to defend a minimal state."),
    ("rawls", "nozick", "against", "Nozick's Anarchy, State, and Utopia answered Rawls three years after A Theory of Justice."),
    ("rawls", "sandel", "against", "Sandel's Liberalism and the Limits of Justice criticizes Rawls's picture of the self as unencumbered."),
    ("adorno", "habermas", "built", "Habermas was Adorno's assistant at the Frankfurt Institute and turned critical theory toward communication."),
    ("kant", "habermas", "built", "Habermas's discourse ethics recasts Kant's universal law as what everyone could agree to in free discussion."),
    ("arendt", "habermas", "built", "Habermas took from Arendt the idea of power as people acting together in public."),
    ("nietzsche", "foucault", "built", "Foucault's genealogy of power takes its method from Nietzsche's Genealogy of Morality."),
    ("beauvoir", "butler", "built", "Butler starts from Beauvoir's claim that one becomes a woman, and pushes it further."),
    ("foucault", "butler", "built", "Butler applies Foucault's idea of power that produces what it governs to sex and gender."),
]

# How a line reads from one end: (kind, this thinker is the line's start) -> heading on this thinker's card
LINK_HEADINGS = [(("built", False), "Built on"), (("against", False), "Argued against"), (("with", None), "Worked with"),
                 (("built", True), "Shaped"), (("against", True), "Answered by")]


def links_of(key):
    """This thinker's lines, grouped for their card: [(heading, [(other thinker's key, note)])]."""
    groups = {}
    for a, b, kind, note in INFLUENCES:
        if key not in (a, b):
            continue
        start = None if kind == "with" else key == a
        groups.setdefault((kind, start), []).append((b if key == a else a, note))
    return [(heading, groups[k]) for k, heading in LINK_HEADINGS if k in groups]


def neighbours(key):
    return {b if key == a else a for a, b, _, _ in INFLUENCES if key in (a, b)}


# ---------- where each thinker comes up in the case set (the cases as written, before any rework) ----------

def mentions(t):
    """[(case index, question index, 'a' or 'b', side label)] for every side that argues from this thinker."""
    from data import CASES
    out = []
    for ci, c in enumerate(CASES):
        for qi, q in enumerate(c["questions"]):
            for side in ("a", "b"):
                s = q["side_" + side]
                if find(s["who"]) is t:
                    out.append((ci, qi, side, s["label"]))
    return out


def _same(a, b):
    a, b = (re.sub(r"[^a-z]+", " ", str(x).lower()).strip() for x in (a, b))
    return a == b or (min(len(a), len(b)) > 30 and (a in b or b in a))


def all_quotes(t):
    """The thinker's quotes: the ones the cases use, then their own, without repeats. [{text, source}]"""
    from data import CASES
    out = []
    for c in CASES:
        for q in c["questions"]:
            for side in ("a", "b"):
                s = q["side_" + side]
                if s.get("quote") and find(s["who"]) is t and not any(_same(s["quote"], o["text"]) for o in out):
                    out.append({"text": s["quote"], "source": s.get("source", "")})
    for q in t["quotes"]:
        if not any(_same(q["text"], o["text"]) for o in out):
            out.append(q)
    return out
