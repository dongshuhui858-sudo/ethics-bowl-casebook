"""Case data for the Casebook.

Titles come from the NHSEB 2026-27 Regional Case Set (UNC Parr Center for Ethics).
The case text is retold in our own words for this demo. On each case page you can
paste the official text to read and mark up the real thing.

Each case has:
  title, playoff (True if it is a possible divisional playoffs case),
  cover: [background colour, ink colour, accent colour, shape] (used if the photo cannot load),
  photo: a public-domain picture from Wikimedia Commons, with its credit and page,
  question: one line for the home page,
  text: the case text, one string per paragraph,
  questions: discussion questions, each with side_a and side_b
             (label, who, argument, and sometimes quote + source),
  dialectic: a view that takes something from both sides.
"""

CASES = [
    {
        "title": "Freedom Hill and Higher Ground",
        "playoff": False,
        "cover": ["#2E7378", "#F2E6C9", "#D9A53A", "stairs"],
        "photo": {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Hurricane_Matthew%2C_Princeville%2C_N.C._Under_Water_-_NC_Guard_Engineers_Begin_Pumping_Operations_to_Reverse_the_Flow_161015-Z-KH871-010.jpg?width=900",
            "credit": "Princeville under water after Hurricane Matthew, 2016. Photo: Lt. Col. Matthew Devivo, N.C. National Guard",
            "page": "https://commons.wikimedia.org/wiki/File:Hurricane_Matthew%2C_Princeville%2C_N.C._Under_Water_-_NC_Guard_Engineers_Begin_Pumping_Operations_to_Reverse_the_Flow_161015-Z-KH871-010.jpg",
        },
        "question": "When staying is dangerous, how much should belonging to a place count?",
        "text": [
            "Princeville, North Carolina, sits on low ground beside the Tar River. People freed from slavery settled there after the Civil War and called it Freedom Hill. In 1885 it became the first town in the United States incorporated by Black Americans.",
            "The town floods. Hurricanes in 1999 and 2016 put much of it under water, and every rescue puts boat crews as well as residents in danger.",
            "Officials now offer a way out: new homes on higher ground nearby. The historic center would be kept as a memorial district, protected but mostly empty.",
            "Some residents are ready to go. Others say the town's meaning is tied to the ground itself. Their ancestors chose this land and governed it themselves when few other places would let them.",
        ],
        "questions": [
            {
                "question": "Who should get the final say on whether the town moves?",
                "side_a": {
                    "label": "The residents",
                    "who": "Locke",
                    "argument": "A community that governs itself should decide its own future. Moving people by policy, even kindly, overrides the self-rule the town was founded to prove.",
                },
                "side_b": {
                    "label": "Everyone who carries the risk",
                    "who": "Mill",
                    "argument": "Rescue crews and taxpayers share the danger and cost of every flood. People affected by a choice have a fair claim to weigh in on it.",
                },
            },
            {
                "question": "Can a memorial keep what matters about a place?",
                "side_a": {
                    "label": "Memory can move",
                    "who": "Hume",
                    "argument": "What ties people to a place is memory and custom, and both travel with people. A protected district and a living community close by can keep the story going.",
                },
                "side_b": {
                    "label": "The ground is the point",
                    "who": "Burke",
                    "argument": "This land was chosen and held by freed people against the odds. Leaving it empty turns a living inheritance into a museum.",
                    "quote": "It becomes a partnership not only between those who are living, but between those who are living, those who are dead, and those who are to be born.",
                    "source": "Reflections on the Revolution in France",
                },
            },
            {
                "question": "Is it fair to ask a historically Black town to give up its land for safety?",
                "side_a": {
                    "label": "Fair, if fully supported",
                    "who": "Rawls",
                    "argument": "If the move is designed around the residents, paid for in full and freely chosen, it can be fair, especially since poorer communities usually carry flood risk alone.",
                },
                "side_b": {
                    "label": "History makes it different",
                    "who": "Locke",
                    "argument": "Black Americans were pushed off their land again and again. Pressure to leave, however gentle, repeats a pattern this town was founded to escape.",
                },
            },
        ],
        "dialectic": "Both sides want the town to survive. They disagree on whether survival means the people or the place. One way through: treat the move as the town's own decision, made by a vote of residents, and keep the old center as a working civic space for meetings, homecomings and burials rather than a museum. Safety comes from where people sleep; identity can come from where they gather.",
    },
    {
        "title": "Biting Back",
        "playoff": False,
        "cover": ["#E98A6C", "#2A1E1A", "#FBF3E4", "split"],
        "photo": {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Sorting_and_packing_tomatoes_at_the_Yauco_Cooperative_Tomato_Growers_Association_1a34052v.jpg?width=900",
            "credit": "Packing tomatoes, Yauco, Puerto Rico, 1942. Photo: Jack Delano, FSA",
            "page": "https://commons.wikimedia.org/wiki/File:Sorting_and_packing_tomatoes_at_the_Yauco_Cooperative_Tomato_Growers_Association_1a34052v.jpg",
        },
        "question": "Where does looking for support end and talking behind someone's back begin?",
        "text": [
            "Maria and a close friend agreed to do a class project together. When it was due, the friend did not show up, and Maria finished it alone.",
            "Hurt, Maria told her family what happened, then a few classmates. The story spread. Before long, people who barely knew the friend were criticizing her.",
            "The friend has not explained herself yet. Maria is not sure whether talking about it was wrong, or whether she was only looking for support.",
        ],
        "questions": [
            {
                "question": "Is it wrong to talk about someone who is not there to answer?",
                "side_a": {
                    "label": "No, people need to process",
                    "who": "Aristotle",
                    "argument": "Anger is not a flaw when it fits the wrong. Telling people you trust how you were hurt is part of handling it well.",
                    "quote": "The man who is angry at the right things and with the right people, and, further, as he ought, when he ought, and as long as he ought, is praised.",
                    "source": "Nicomachean Ethics, Book IV",
                },
                "side_b": {
                    "label": "Yes, it judges without a hearing",
                    "who": "Kant",
                    "argument": "Respect is owed even to people who let us down. Laying out her faults to people who cannot hear her side treats the friend as material for our own relief.",
                },
            },
            {
                "question": "Does it matter who Maria told?",
                "side_a": {
                    "label": "Yes, family is different",
                    "who": "Hume",
                    "argument": "We naturally turn to the people closest to us. Telling family is asking for comfort, not asking anyone to take sides.",
                },
                "side_b": {
                    "label": "No, stories travel",
                    "who": "Mill",
                    "argument": "Once a story is told, the teller cannot control where it goes. Damage to the friend's reputation was a foreseeable result either way.",
                },
            },
            {
                "question": "What does Maria owe her friend now?",
                "side_a": {
                    "label": "A direct conversation",
                    "who": "Aristotle",
                    "argument": "Real friends correct each other face to face. The friendship is worth more than winning the story.",
                },
                "side_b": {
                    "label": "Nothing until she explains",
                    "who": "Hume",
                    "argument": "Promises hold because people keep them. The friend broke hers first, so Maria can wait for an explanation before she makes repairs.",
                },
            },
        ],
        "dialectic": "Venting and gossip can use the same words; what differs is the purpose. Talking to get support, to people who will help her calm down, fits. Talking to win people to her side does not. A fair path: stop the spread, tell the friend directly how it felt, and give her the hearing the rumor never did.",
    },
    {
        "title": "The Man Who Never Was",
        "playoff": False,
        "cover": ["#2F4B8A", "#F4EFE2", "#E98A6C", "waves"],
        "photo": {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Cadiz._Puerta_de_Tierra_LCCN2017660397.jpg?width=900",
            "credit": "Cadiz, Spain, about 1890. Photochrom print, Library of Congress",
            "page": "https://commons.wikimedia.org/wiki/File:Cadiz._Puerta_de_Tierra_LCCN2017660397.jpg",
        },
        "question": "Can a great outcome make it right to use someone's body without consent?",
        "text": [
            "In 1943 the Allies were preparing to invade Sicily and needed German commanders to expect an attack somewhere else. British intelligence planned a deception later known as Operation Mincemeat.",
            "They used the body of Glyndwr Michael, a Welsh man who had been homeless and had died after swallowing rat poison. They dressed him as a Royal Marines officer, invented a life for him, and attached a briefcase holding fake letters that pointed to landings in Greece and Sardinia.",
            "A submarine released the body off the coast of Spain. The papers reached German intelligence, and the deception is widely credited with helping the invasion.",
            "No relative agreed to any of this. Michael was buried under the false name, and his real name was added to the grave decades later.",
        ],
        "questions": [
            {
                "question": "Can saving many lives justify using a body without consent?",
                "side_a": {
                    "label": "Yes",
                    "who": "Mill",
                    "argument": "The deception likely saved many lives. The man could no longer be harmed, so the good done decides it.",
                },
                "side_b": {
                    "label": "No",
                    "who": "Kant",
                    "argument": "A person does not stop mattering at death. Turning him into a prop, without asking anyone who could speak for him, uses him merely as a means.",
                    "quote": "Act in such a way that you treat humanity, whether in your own person or in the person of any other, never merely as a means to an end, but always at the same time as an end.",
                    "source": "Groundwork of the Metaphysics of Morals",
                },
            },
            {
                "question": "Does it matter that he was poor and had no one to object?",
                "side_a": {
                    "label": "Yes, it shows who gets used",
                    "who": "Rawls",
                    "argument": "The plan worked partly because no family was likely to ask questions. A fair society checks how its choices land on the people with the least power.",
                },
                "side_b": {
                    "label": "No, the same rule applies to anyone",
                    "who": "Bentham",
                    "argument": "Each person counts for one. If using a body is right here, it would be right for anyone; his status does not change the sum.",
                },
            },
            {
                "question": "Is deception in war different from deception in peace?",
                "side_a": {
                    "label": "Yes",
                    "who": "Hobbes",
                    "argument": "War suspends the ordinary trust that makes honesty a duty between people.",
                    "quote": "Force and fraud are in war the two cardinal virtues.",
                    "source": "Leviathan",
                },
                "side_b": {
                    "label": "No",
                    "who": "Kant",
                    "argument": "A lie is wrong because of what it is, not because of who hears it. War may excuse a great deal, but it does not turn lying into honesty.",
                },
            },
        ],
        "dialectic": "Both sides agree the man mattered. The question is whether honoring him and using him could go together. A synthesis: wartime necessity may justify the deception, but it creates a debt, paid by telling the truth afterward, naming him, and remembering him as someone who served. The name finally added to his grave is a late payment of that debt.",
    },
    {
        "title": "A Generational Deal",
        "playoff": False,
        "cover": ["#E3B95A", "#3B2A1E", "#B0472F", "arch"],
        "photo": {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/An_old_house_almost_hidden_by_sunflowers_in_Rodney%2C_Mississippi.jpg?width=900",
            "credit": "An old house among sunflowers, Rodney, Mississippi, 1940. Photo: Marion Post Wolcott, FSA",
            "page": "https://commons.wikimedia.org/wiki/File:An_old_house_almost_hidden_by_sunflowers_in_Rodney%2C_Mississippi.jpg",
        },
        "question": "Do we owe the older generation relief, or should help follow need?",
        "text": [
            "Home values have climbed, and property taxes have climbed with them. For older owners living on fixed incomes, the bill can grow faster than their income.",
            "Several states respond with relief based on age, such as tax freezes, exemptions or credits for seniors.",
            "Critics say age is a rough stand-in for need. Some retirees are wealthy, while young people trying to buy a first home face high prices and may end up carrying more of the tax load.",
        ],
        "questions": [
            {
                "question": "Do we owe older people something for what they built?",
                "side_a": {
                    "label": "Yes",
                    "who": "Burke",
                    "argument": "Older residents built the neighborhoods younger people now want. Keeping them in their homes keeps faith with that work.",
                },
                "side_b": {
                    "label": "Not as a group",
                    "who": "Nozick",
                    "argument": "No contract was signed between generations. What people are owed comes from agreements they made, not from the year they were born.",
                },
            },
            {
                "question": "Should help follow age or need?",
                "side_a": {
                    "label": "Age",
                    "who": "Hume",
                    "argument": "Simple general rules are useful even when they are imperfect. An age rule is easy to run and spares people the embarrassment of proving they are poor.",
                },
                "side_b": {
                    "label": "Need",
                    "who": "Rawls",
                    "argument": "Choose the rule as if you did not know which generation or bank balance you would get. You would aim help at whoever is worst off, not at a birth year.",
                    "quote": "Justice is the first virtue of social institutions, as truth is of systems of thought.",
                    "source": "A Theory of Justice",
                },
            },
            {
                "question": "Is it fair that keeping elders in their homes keeps young buyers out?",
                "side_a": {
                    "label": "Yes, stability matters",
                    "who": "Burke",
                    "argument": "Neighborhoods are held together by people who stay. Some cost to newcomers is the price of a community that lasts.",
                },
                "side_b": {
                    "label": "No",
                    "who": "Mill",
                    "argument": "Homes do the most good when they go to the people who need them most. A rule that freezes owners in place blocks that.",
                },
            },
        ],
        "dialectic": "The duty to elders and the duty to need can both hold if relief follows the person rather than the birthday. One version: let older owners with low incomes defer the tax and pay it when the house is sold. Elders stay in their homes, and the cost is not simply moved onto young buyers.",
    },
    {
        "title": "Papal Authority",
        "playoff": False,
        "cover": ["#6D3B5C", "#F6D9C9", "#E3B95A", "rings"],
        "photo": {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/St._Peter%27s_Place%2C_the_obelisk%2C_Rome%2C_Italy-LCCN2001700929.jpg?width=900",
            "credit": "St. Peter's Square, Rome, 1890s. Photochrom print, Library of Congress",
            "page": "https://commons.wikimedia.org/wiki/File:St._Peter%27s_Place%2C_the_obelisk%2C_Rome%2C_Italy-LCCN2001700929.jpg",
        },
        "question": "Should a religious leader have a say in public debates about technology?",
        "text": [
            "Pope Leo XIV released an encyclical, a formal teaching letter, about artificial intelligence.",
            "It drew attention well beyond the Catholic Church. People working in technology and economics, and people of other faiths and of none, read and argued about it.",
            "That raised an old question in a new field. When a religious leader speaks about technology and the economy, is it moral guidance that everyone should weigh, or a voice that belongs inside its own community?",
        ],
        "questions": [
            {
                "question": "Should religious leaders weigh in on technology at all?",
                "side_a": {
                    "label": "Yes, every voice helps",
                    "who": "Mill",
                    "argument": "Shutting out any view robs everyone of the chance to test their own. A pope's argument should be heard and judged like anyone else's.",
                    "quote": "If all mankind minus one, were of one opinion, and only one person were of the contrary opinion, mankind would be no more justified in silencing that one person.",
                    "source": "On Liberty",
                },
                "side_b": {
                    "label": "Only for their own followers",
                    "who": "Locke",
                    "argument": "Church and government have different jobs. Religious authority can guide believers, but it has no standing to direct public policy.",
                },
            },
            {
                "question": "Can arguments from faith count in public debate?",
                "side_a": {
                    "label": "Only if translated",
                    "who": "Rawls",
                    "argument": "In a country of many faiths, laws should rest on reasons any citizen could accept. Faith can inspire an argument, but the argument has to stand without it.",
                },
                "side_b": {
                    "label": "They count as they are",
                    "who": "Aquinas",
                    "argument": "Faith and reason do not compete. Much of what religion teaches about human dignity can be reached by reason, so it belongs in the conversation.",
                },
            },
            {
                "question": "Does a moral leader need technical expertise to be heard?",
                "side_a": {
                    "label": "No, ethics is the point",
                    "who": "Kant",
                    "argument": "Moral questions belong to every rational person. You do not need to build an AI to ask whether it treats people with dignity.",
                },
                "side_b": {
                    "label": "Yes, competence matters",
                    "who": "Plato",
                    "argument": "We do not let someone steer a ship because they mean well. Advice about a technology should come from people who understand it.",
                },
            },
        ],
        "dialectic": "The worry is authority; the hope is insight. A pope's letter can enter public debate the way any serious essay does: its arguments judged on their merits, its authority binding only on those who accept it. Moral vision and technical knowledge can then check each other instead of competing.",
    },
    {
        "title": "For the Love of Timmy",
        "playoff": True,
        "cover": ["#9EBBE8", "#1D2B45", "#F6F1E7", "sun"],
        "photo": {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/HIHWNMS_Breaching_humpback_Whale_%2848783306271%29.jpg?width=900",
            "credit": "A humpback whale breaching. Photo: NOAA National Marine Sanctuaries",
            "page": "https://commons.wikimedia.org/wiki/File:HIHWNMS_Breaching_humpback_Whale_%2848783306271%29.jpg",
        },
        "question": "Was the rescue compassion well spent, or money that could have done more elsewhere?",
        "text": [
            "A humpback whale that people called Timmy became stranded in the Baltic Sea.",
            "Many people followed the story, and an expensive rescue, supported by donations, got her back into the water.",
            "She died soon after she was released. Some saw the rescue as simple decency. Others asked whether the money could have helped far more animals, and whether people bear some responsibility for harm to wildlife in the first place.",
        ],
        "questions": [
            {
                "question": "Was the rescue worth what it cost?",
                "side_a": {
                    "label": "Yes",
                    "who": "Rousseau",
                    "argument": "Pity comes before reasoning; we feel it for any creature that suffers. A public that rushes to help a dying whale is showing something worth keeping.",
                },
                "side_b": {
                    "label": "No",
                    "who": "Singer",
                    "argument": "Good intentions are judged by what they achieve. The same money could have protected many more animals.",
                },
            },
            {
                "question": "Do we owe more to an animal we can see than to many we cannot?",
                "side_a": {
                    "label": "Yes, closeness matters",
                    "who": "Hume",
                    "argument": "Our sympathy is strongest for what is near and vivid. A morality that ignores that asks people to feel what they cannot.",
                },
                "side_b": {
                    "label": "No",
                    "who": "Singer",
                    "argument": "Distance and visibility do not change how much a creature suffers. A whale on the news counts no more than whales we never hear about.",
                },
            },
            {
                "question": "Are people responsible for helping wildlife they may have harmed?",
                "side_a": {
                    "label": "Yes",
                    "who": "Kant",
                    "argument": "How we treat animals shapes who we are. Walking away from harm we helped cause would make us harder people.",
                },
                "side_b": {
                    "label": "Fix causes, not cases",
                    "who": "Mill",
                    "argument": "The best way to take responsibility is to change the conditions that harm animals, not to pay for single rescues.",
                },
            },
        ],
        "dialectic": "Compassion is not the problem; where it is aimed is. A public that cares about one whale can be invited to care about what strands whales. Keep the rescue, and put part of the attention and money it draws toward prevention.",
    },
    {
        "title": "A Matter of Life and Data",
        "playoff": False,
        "cover": ["#5E7A3A", "#F1EBD8", "#E3B95A", "grid"],
        "photo": {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Cottage_Hospital%2C_Ventnor%2C_Isle_of_Wight%2C_England%2C_ca._1899.jpg?width=900",
            "credit": "Cottage Hospital, Ventnor, England, about 1899. Photochrom print, Library of Congress",
            "page": "https://commons.wikimedia.org/wiki/File:Cottage_Hospital%2C_Ventnor%2C_Isle_of_Wight%2C_England%2C_ca._1899.jpg",
        },
        "question": "Who knows Margaret's wishes better: a model of her data or the son who knows her?",
        "text": [
            "Margaret, 78, had a stroke and can no longer communicate. Her son David is her surrogate, the person who makes treatment decisions for her.",
            "The hospital uses an AI system that estimates what a patient would probably want, based on her records and on choices made by people like her.",
            "David has to weigh that estimate against his own sense of his mother. Her values may also have changed over the years, which neither the data nor David can know for certain.",
        ],
        "questions": [
            {
                "question": "Whose judgment should count more: the model or the son?",
                "side_a": {
                    "label": "The model",
                    "who": "Bentham",
                    "argument": "Grief and guilt bend judgment. A careful estimate built from her own records may track her wishes more closely than a frightened son can.",
                },
                "side_b": {
                    "label": "The son",
                    "who": "Aristotle",
                    "argument": "Good judgment comes from knowing someone's character over years, not from averages. David has seen how she lives.",
                },
            },
            {
                "question": "Can a prediction respect a person's autonomy?",
                "side_a": {
                    "label": "Yes, it follows her choices",
                    "who": "Mill",
                    "argument": "Respecting her means following what she would choose. Any tool that gets closer to that serves her freedom.",
                },
                "side_b": {
                    "label": "No",
                    "who": "Kant",
                    "argument": "Autonomy means giving the law to yourself. A guess built from other people's patterns is not her will.",
                },
            },
            {
                "question": "If her values changed, which Margaret counts?",
                "side_a": {
                    "label": "Her latest views",
                    "who": "Locke",
                    "argument": "A person is held together by memory and consciousness. The Margaret of recent years is the one with the strongest claim.",
                },
                "side_b": {
                    "label": "Her whole life",
                    "who": "Aristotle",
                    "argument": "A life is judged as a whole. One recent stretch should not erase what she stood for over decades.",
                },
            },
        ],
        "dialectic": "The estimate and the son are both evidence about one person. Use the model to question David's picture of his mother and David to question the model's, then let the decision rest with the person who can be held responsible for it: the surrogate, now better informed.",
    },
    {
        "title": "Our Best Baby",
        "playoff": True,
        "cover": ["#EFC3B6", "#6D3B5C", "#B0472F", "rings"],
        "photo": {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Better_baby_contest-_Indiana_State_Fair_-_DPLA_-_0cbae7dafb7b902fe2652679ef9a5f2e.jpg?width=900",
            "credit": "Better Baby Contest poster, Indiana State Fair. Digital Public Library of America",
            "page": "https://commons.wikimedia.org/wiki/File:Better_baby_contest-_Indiana_State_Fair_-_DPLA_-_0cbae7dafb7b902fe2652679ef9a5f2e.jpg",
        },
        "question": "Is choosing a child's traits different from preventing disease?",
        "text": [
            "A couple going through IVF can have their embryos screened before one is implanted.",
            "The company they are considering tests for serious genetic diseases. It also offers to rank embryos by predicted traits such as height and intelligence.",
            "Avoiding disease seems reasonable to both of them. They are less sure about choosing traits, and about whether that much control changes what it means to have a child.",
        ],
        "questions": [
            {
                "question": "Is screening out disease different from choosing traits?",
                "side_a": {
                    "label": "Yes",
                    "who": "Aristotle",
                    "argument": "Health is part of any good life, whatever the child goes on to want. Height and test scores are the parents' preferences.",
                },
                "side_b": {
                    "label": "No",
                    "who": "Mill",
                    "argument": "Both aim at a better life for the child. Drawing a line between them is harder than it looks.",
                },
            },
            {
                "question": "If no one is harmed, is it the parents' choice?",
                "side_a": {
                    "label": "Yes",
                    "who": "Mill",
                    "argument": "Over their own lives, adults decide. How parents shape their family's chances is their business.",
                    "quote": "The only purpose for which power can be rightfully exercised over any member of a civilized community, against his will, is to prevent harm to others.",
                    "source": "On Liberty",
                },
                "side_b": {
                    "label": "No, the child is someone too",
                    "who": "Kant",
                    "argument": "Picking traits makes the child an answer to the parents' plans. A person should be welcomed as an end in themself, not built to order.",
                },
            },
            {
                "question": "Does so much control take away the gift of a child?",
                "side_a": {
                    "label": "Yes",
                    "who": "Sandel",
                    "argument": "Children are not products we design. Accepting them as they come teaches the kind of love parenting needs.",
                },
                "side_b": {
                    "label": "No",
                    "who": "Locke",
                    "argument": "Parents already shape children through food, school and care. Choosing well at the start is one more part of that duty.",
                },
            },
        ],
        "dialectic": "The line both sides can share is the child's open future. Screening that protects the child's health widens it; ranking for traits the parents prize narrows it to their plans. That points to allowing the first, being wary of the second, and keeping every choice about the child's sake rather than the parents' wishes.",
    },
    {
        "title": "United We School",
        "playoff": False,
        "cover": ["#B0472F", "#F7E8D8", "#2E7378", "arch"],
        "photo": {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/School_children%2C_in_May_1942%2C_Southington%2C_Conn.1a35008v.jpg?width=900",
            "credit": "School children, Southington, Connecticut, 1942. Photo: Charles Fenno Jacobs, OWI",
            "page": "https://commons.wikimedia.org/wiki/File:School_children%2C_in_May_1942%2C_Southington%2C_Conn.1a35008v.jpg",
        },
        "question": "Is a school for one community self-determination, or a new kind of segregation?",
        "text": [
            "In some rural areas, charter schools have opened that serve almost entirely one cultural or ethnic community.",
            "Some were founded to revive a language. Others were started by families whose children were bullied at their old schools.",
            "Nobody is assigned to these schools; families choose them. Critics still ask whether schools this uniform add up to a new kind of segregation, and whether they prepare students to live alongside people unlike themselves.",
        ],
        "questions": [
            {
                "question": "Is choosing to be together the same as being kept apart?",
                "side_a": {
                    "label": "No",
                    "who": "Locke",
                    "argument": "Freedom includes the freedom to associate. A community gathering by choice is not the same as one shut out by force.",
                },
                "side_b": {
                    "label": "The effects can be the same",
                    "who": "Rawls",
                    "argument": "Fair chances depend on what institutions do, not only on why people joined them. Separate schools can still mean unequal schools.",
                },
            },
            {
                "question": "What is school for: community or citizenship?",
                "side_a": {
                    "label": "Community",
                    "who": "Burke",
                    "argument": "Public life grows from love for the small group we belong to. A school that keeps a language alive feeds that root.",
                    "quote": "To be attached to the subdivision, to love the little platoon we belong to in society, is the first principle (the germ as it were) of public affections.",
                    "source": "Reflections on the Revolution in France",
                },
                "side_b": {
                    "label": "Citizenship",
                    "who": "Dewey",
                    "argument": "Schools are where children practice living with people unlike themselves. A democracy needs that practice.",
                },
            },
            {
                "question": "Does protecting children from bullying change the answer?",
                "side_a": {
                    "label": "Yes",
                    "who": "Mill",
                    "argument": "Preventing harm comes first. Families who left to keep their children safe were right to go.",
                },
                "side_b": {
                    "label": "Fix the school that failed them",
                    "who": "Aristotle",
                    "argument": "A city should form good citizens together. The answer to bullying is a better shared school, not separate ones.",
                },
            },
        ],
        "dialectic": "Self-determination and integration can meet halfway. Let the school keep its language and culture, and build in real contact with the wider community: shared sports, exchanges, joint civic projects. The school becomes a home base rather than a wall.",
    },
    {
        "title": "Elucktoral College",
        "playoff": True,
        "cover": ["#1E2230", "#E3B95A", "#E98A6C", "grid"],
        "photo": {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Delta_County_Fair%2C_Colorado1a34205v.jpg?width=900",
            "credit": "Delta County Fair, Colorado, 1940. Photo: Russell Lee, FSA",
            "page": "https://commons.wikimedia.org/wiki/File:Delta_County_Fair%2C_Colorado1a34205v.jpg",
        },
        "question": "Is a lottery a fairer way to share power than an election?",
        "text": [
            "Two friends, Mia and Theo, argue about a bold idea: replace elected legislatures with committees of citizens chosen by lottery.",
            "Mia likes that everyone would have the same chance to hold office, not only people with money or connections.",
            "Theo answers that voting is how citizens consent to be governed, and that a random draw could put people in charge who do not know what they are doing.",
        ],
        "questions": [
            {
                "question": "Is a lottery more equal than an election?",
                "side_a": {
                    "label": "Yes",
                    "who": "Aristotle",
                    "argument": "Ancient democracies filled most offices by lot because elections favor the rich and famous.",
                    "quote": "The appointment of magistrates by lot is thought to be democratical, and the election of them oligarchical.",
                    "source": "Politics, Book IV",
                },
                "side_b": {
                    "label": "No, elections pick the able",
                    "who": "Madison",
                    "argument": "Representatives chosen by voters can refine public opinion. Chance cannot.",
                },
            },
            {
                "question": "Does government need our consent through voting?",
                "side_a": {
                    "label": "Consent can come from fair rules",
                    "who": "Rawls",
                    "argument": "If everyone would agree to the procedure in advance, its results are legitimate. A fair lottery can pass that test.",
                },
                "side_b": {
                    "label": "Yes",
                    "who": "Locke",
                    "argument": "Political power comes from the consent of the governed. A random draw skips the step where people agree.",
                    "quote": "No one can be put out of this estate, and subjected to the political power of another, without his own consent.",
                    "source": "Second Treatise of Government",
                },
            },
            {
                "question": "Should competence decide who governs?",
                "side_a": {
                    "label": "No, ordinary judgment is enough",
                    "who": "Rousseau",
                    "argument": "The general will belongs to the people as a whole. Ordinary citizens can tell what serves everyone.",
                },
                "side_b": {
                    "label": "Yes",
                    "who": "Plato",
                    "argument": "Ruling is a skill like steering a ship. We should want the most capable people at the helm.",
                },
            },
        ],
        "dialectic": "Mia wants equal access; Theo wants consent and skill. A mixed design answers both: keep an elected chamber, and add a citizens' assembly chosen by lot that reviews laws with expert help. Voters consent to the system, and ordinary people get a real seat in it.",
    },
    {
        "title": "Not in My Cloud",
        "playoff": True,
        "cover": ["#6F8796", "#F3EEE4", "#1E2230", "stairs"],
        "photo": {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/TVA_Linemen.jpg?width=900",
            "credit": "Tennessee Valley Authority linemen. Photo: Alfred T. Palmer",
            "page": "https://commons.wikimedia.org/wiki/File:TVA_Linemen.jpg",
        },
        "question": "Can a town refuse infrastructure the rest of the country wants?",
        "text": [
            "Demand for AI has set off a boom in large data centers, buildings full of computers that use a great deal of electricity and water.",
            "In New York, residents pushed back over rising power bills, water use and pollution, and the state put a one-year pause on new large data centers.",
            "Supporters point to jobs, tax revenue and the country's growing need for computing. Opponents ask why their neighborhoods should carry the costs.",
        ],
        "questions": [
            {
                "question": "Can a community refuse something the country needs?",
                "side_a": {
                    "label": "Yes",
                    "who": "Locke",
                    "argument": "People have a right to their land, health and property. Costs pushed onto them without their say are a kind of taking.",
                    "quote": "No one ought to harm another in his life, health, liberty, or possessions.",
                    "source": "Second Treatise of Government",
                },
                "side_b": {
                    "label": "No",
                    "who": "Bentham",
                    "argument": "Jobs and services reach millions. If every town says no, nobody gets them.",
                },
            },
            {
                "question": "Who should pay for the power and water?",
                "side_a": {
                    "label": "The companies",
                    "who": "Mill",
                    "argument": "Whoever creates a cost should carry it. Neighbors should not pay higher bills for someone else's profit.",
                },
                "side_b": {
                    "label": "Everyone who benefits",
                    "who": "Rawls",
                    "argument": "Computing serves the whole country, so the burden should be shared fairly across it rather than landing on a few towns.",
                },
            },
            {
                "question": "Is a pause a fair compromise or just delay?",
                "side_a": {
                    "label": "A fair compromise",
                    "who": "Aristotle",
                    "argument": "Good judgment often finds the middle between rushing ahead and refusing outright. A pause buys time to get the rules right.",
                },
                "side_b": {
                    "label": "Just delay",
                    "who": "Bentham",
                    "argument": "Every year of waiting has costs too. A pause without a plan only postpones the decision.",
                },
            },
        ],
        "dialectic": "Neither a veto nor a free pass. Let data centers be built where they pay their full costs: their own power and water, fees that lower local bills, and a real say for neighbors in where they go. The country gets its computing, and the town is not asked to subsidize it.",
    },
    {
        "title": "A Sacred Divide",
        "playoff": False,
        "cover": ["#D8CFC0", "#6D3B5C", "#2F4B8A", "arch"],
        "photo": {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Einsiedeln%2C_interior_of_Church%2C_Schwyz%2C_Switzerland-LCCN2001703082.jpg?width=900",
            "credit": "Einsiedeln Abbey church, Switzerland, 1890s. Photochrom print, Library of Congress",
            "page": "https://commons.wikimedia.org/wiki/File:Einsiedeln%2C_interior_of_Church%2C_Schwyz%2C_Switzerland-LCCN2001703082.jpg",
        },
        "question": "Should parents pass on what they believe, or leave children free to choose?",
        "text": [
            "A married couple planning to have children disagrees about religion.",
            "One partner grew up religious and has left the faith. They want the children to learn about religion and then decide for themselves.",
            "The other is still a believer and thinks religious formation from early childhood is essential, partly because they believe the stakes reach beyond this life.",
        ],
        "questions": [
            {
                "question": "Should children be raised in a faith or left to choose?",
                "side_a": {
                    "label": "Left to choose",
                    "who": "Mill",
                    "argument": "A life goes better when the person living it chose its shape. Children should get to find their own way.",
                    "quote": "There should be different experiments of living.",
                    "source": "On Liberty",
                },
                "side_b": {
                    "label": "Raised in it",
                    "who": "Aristotle",
                    "argument": "Character grows out of habits started young. Parents who think something is true would let their child down by staying neutral.",
                    "quote": "It makes no small difference, then, whether we form habits of one kind or of another from our very youth.",
                    "source": "Nicomachean Ethics, Book II",
                },
            },
            {
                "question": "Is a neutral upbringing really neutral?",
                "side_a": {
                    "label": "Yes",
                    "who": "Kant",
                    "argument": "Teaching children to think for themselves gives them no answer in advance. That is as close to neutral as parents can get.",
                },
                "side_b": {
                    "label": "No",
                    "who": "Burke",
                    "argument": "Every home passes on some way of life. Leaving faith out teaches that it is optional, which is itself a view.",
                },
            },
            {
                "question": "How much should eternal stakes count?",
                "side_a": {
                    "label": "A great deal, if you believe them",
                    "who": "Pascal",
                    "argument": "If the stakes are infinite, even a small chance of being right outweighs everything else.",
                },
                "side_b": {
                    "label": "They cannot override the other parent",
                    "who": "Locke",
                    "argument": "Belief cannot be forced into anyone. One parent's certainty does not give them the right to decide alone.",
                },
            },
        ],
        "dialectic": "Both parents want children who can choose well. One path is to raise them inside one tradition while being honest about the other parent's journey: practice, and also questions that are welcome at the table. Formation and freedom need not be opposites if the formation includes the freedom to leave.",
    },
    {
        "title": "A Grade by Any Other Name",
        "playoff": True,
        "cover": ["#A9CBB7", "#1E3B33", "#B0472F", "split"],
        "photo": {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Neuschwanstein_study_00181u.jpg?width=900",
            "credit": "The study at Neuschwanstein, 1886. Photo: Josef Albert",
            "page": "https://commons.wikimedia.org/wiki/File:Neuschwanstein_study_00181u.jpg",
        },
        "question": "Do grades get in the way of learning, or are they how learning gets noticed?",
        "text": [
            "A history teacher gives students an option: skip letter grades and get written feedback instead.",
            "Two students take opposite views. One thinks grades make people chase points instead of understanding.",
            "The other thinks grades are useful information and a reason to work hard, and that colleges and scholarships will look for them anyway.",
        ],
        "questions": [
            {
                "question": "Do grades get in the way of learning?",
                "side_a": {
                    "label": "Yes",
                    "who": "Aristotle",
                    "argument": "Knowing is good in itself. A grade turns learning into a means to something else.",
                    "quote": "All men by nature desire to know.",
                    "source": "Metaphysics, Book I",
                },
                "side_b": {
                    "label": "No",
                    "who": "Locke",
                    "argument": "Praise and blame move people more than almost anything. Grades give honest information and a reason to keep going.",
                    "quote": "Esteem and disgrace are, of all others, the most powerful incentives to the mind.",
                    "source": "Some Thoughts Concerning Education",
                },
            },
            {
                "question": "Is learning for its own sake realistic for most students?",
                "side_a": {
                    "label": "Yes",
                    "who": "Plato",
                    "argument": "Everyone can come to love learning once they taste real understanding. Schools should aim for that.",
                },
                "side_b": {
                    "label": "No",
                    "who": "Hume",
                    "argument": "Reason does not move us by itself; desire does. Students need incentives they actually feel.",
                    "quote": "Reason is, and ought only to be the slave of the passions.",
                    "source": "A Treatise of Human Nature",
                },
            },
            {
                "question": "Is it fair to drop grades while colleges still use them?",
                "side_a": {
                    "label": "Fair, if optional",
                    "who": "Mill",
                    "argument": "Students can weigh the tradeoff themselves. Offering a choice respects their freedom.",
                },
                "side_b": {
                    "label": "Unfair",
                    "who": "Rawls",
                    "argument": "Students who pick feedback may lose out later, and those with the least support are the least able to absorb that risk.",
                },
            },
        ],
        "dialectic": "Grades are information; the harm comes when they become the goal. Keep a grade for the record and lead with the written feedback, so students see what to work on before they see the letter. Credentials and curiosity can share the same page.",
    },
    {
        "title": "Face Off",
        "playoff": True,
        "cover": ["#C9574A", "#FBE9DD", "#1E2230", "split"],
        "photo": {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Flying_spot_scanner_television_studio_1931.png?width=900",
            "credit": "A face being scanned in an early television studio, 1931. Drawing: Delbert E. Replogle",
            "page": "https://commons.wikimedia.org/wiki/File:Flying_spot_scanner_television_studio_1931.png",
        },
        "question": "Who owns your face once it can be copied?",
        "text": [
            "Film studios have scanned the bodies and faces of background actors, creating digital replicas that can be reused.",
            "As AI makes these replicas more convincing, companies offer contracts to license a person's likeness, sometimes including use after death.",
            "Performers and lawmakers are asking whether anyone can truly agree in advance to uses no one can foresee, and who should control a likeness once the person is gone.",
        ],
        "questions": [
            {
                "question": "Is your likeness your property?",
                "side_a": {
                    "label": "Yes",
                    "who": "Locke",
                    "argument": "Your body and likeness are your first property, and nobody may take them without your agreement.",
                    "quote": "Every man has a property in his own person: this nobody has any right to but himself.",
                    "source": "Second Treatise of Government",
                },
                "side_b": {
                    "label": "It is more than property",
                    "who": "Kant",
                    "argument": "Property can be sold. A person's face carries their dignity, which has no price.",
                    "quote": "In the kingdom of ends everything has either a price or a dignity.",
                    "source": "Groundwork of the Metaphysics of Morals",
                },
            },
            {
                "question": "Can you agree ahead of time to uses no one can foresee?",
                "side_a": {
                    "label": "Yes",
                    "who": "Mill",
                    "argument": "Adults may make their own deals, including risky ones. Banning them blocks work and income people freely want.",
                },
                "side_b": {
                    "label": "No",
                    "who": "Rawls",
                    "argument": "Agreement only counts when the background is fair. A background actor who needs the job is not bargaining as an equal.",
                },
            },
            {
                "question": "Who should control a likeness after death?",
                "side_a": {
                    "label": "The family",
                    "who": "Burke",
                    "argument": "What a person leaves behind passes to those who carry on their name. Families are the natural guardians of a likeness.",
                },
                "side_b": {
                    "label": "No one should profit from it",
                    "who": "Kant",
                    "argument": "A person is not a resource to be used once they can no longer object. Some things should simply rest.",
                },
            },
        ],
        "dialectic": "Licensing can be fair if consent stays alive: specific uses named in advance, pay for each use, the right to take it back, and a default of no use after death unless the person clearly chose otherwise. That keeps the opportunity without losing the person.",
    },
    {
        "title": "Playing It Safe",
        "playoff": False,
        "cover": ["#E0823A", "#1E2230", "#F7E8D8", "sun"],
        "photo": {
            "url": "https://commons.wikimedia.org/wiki/Special:FilePath/Shasta_Dam%2C_California_in_June_1942_construction_detail%2C_from-_Central_tower_from_which_cable_buckets_carry_materials_1a34232v_%28cropped%29.jpg?width=900",
            "credit": "Shasta Dam tower under construction, California, 1942. Photo: Russell Lee, FSA",
            "page": "https://commons.wikimedia.org/wiki/File:Shasta_Dam%2C_California_in_June_1942_construction_detail%2C_from-_Central_tower_from_which_cable_buckets_carry_materials_1a34232v_%28cropped%29.jpg",
        },
        "question": "When is caution wisdom, and when is it a way of not living?",
        "text": [
            "Alex is about to graduate from high school and keeps turning down risky opportunities.",
            "His grandfather Frank built his life on taking chances and is proud of it. He thinks Alex is missing out.",
            "Alex thinks his caution is sensible, especially when other people could be affected. Frank thinks you only learn which risks are worth taking by taking some.",
        ],
        "questions": [
            {
                "question": "Is avoiding risk wise, or a life half lived?",
                "side_a": {
                    "label": "Wise",
                    "who": "Aristotle",
                    "argument": "Courage sits between fear and rashness. Saying no to a risk that gains little is not cowardice.",
                },
                "side_b": {
                    "label": "A life half lived",
                    "who": "Mill",
                    "argument": "People grow by trying their own way of living. A life spent dodging risk lets others decide what it becomes.",
                },
            },
            {
                "question": "Who decides which risks are reasonable?",
                "side_a": {
                    "label": "Alex",
                    "who": "Mill",
                    "argument": "Over his own life, each person is the best judge. Frank can advise, but the call is Alex's.",
                },
                "side_b": {
                    "label": "Experience",
                    "who": "Burke",
                    "argument": "Older generations carry lessons young people have not had time to learn. Frank's view deserves real weight.",
                },
            },
            {
                "question": "Does it change things when others could be hurt?",
                "side_a": {
                    "label": "Yes",
                    "who": "Mill",
                    "argument": "Risking yourself is your business; risking others is not. Caution about their safety is a duty.",
                },
                "side_b": {
                    "label": "Not always",
                    "who": "Nietzsche",
                    "argument": "Every great life puts something at stake, including for the people nearby. Playing safe can be its own way of letting them down.",
                    "quote": "Build your cities on the slopes of Vesuvius!",
                    "source": "The Gay Science",
                },
            },
        ],
        "dialectic": "Courage is not the opposite of caution; it is caution aimed at the right things. Alex can keep saying no to risks that endanger others and start saying yes to risks where the main cost is his own discomfort. Frank's point and Alex's point turn out to be about different kinds of risk.",
    },
]
