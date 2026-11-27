import json
import os
import textwrap

PLAYERS_FILE = "players.json"
MAX_LINE_WIDTH = 76

ENDING_SCENES = {
    "m_ending_dead",
    "m_ending_zephyr",
    "m_ending_regular",
    "p_ending_dead_pirates",
    "p_ending_dead_storm",
    "p_ending_damaged_ship",
    "p_ending_alive",
}


def format_block(text, width=MAX_LINE_WIDTH):
    if not width:
        return text
    paragraphs = text.split("\n")
    wrapped_lines = []
    for para in paragraphs:
        if not para.strip():
            wrapped_lines.append("")
        else:
            wrapped_lines.extend(
                textwrap.wrap(
                    para,
                    width=width,
                    break_long_words=False,
                    break_on_hyphens=False,
                )
            )
    return "\n".join(wrapped_lines)


class QuestGame:
    def __init__(self, players_file=PLAYERS_FILE, wrap_width=MAX_LINE_WIDTH):
        self.players_file = players_file
        self.wrap_width = wrap_width
        self.players = {}
        self.load_players()

    def load_players(self):
        if not os.path.exists(self.players_file):
            self.players = {}
            return
        try:
            with open(self.players_file, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                loaded = {}
                for k, v in raw.items():
                    uid = int(k)
                    if isinstance(v, dict):
                        v.setdefault("user_id", uid)
                        loaded[uid] = v
                self.players = loaded
            else:
                self.players = {}
        except (json.JSONDecodeError, OSError, ValueError):
            self.players = {}

    def create_player(
            self,
            user_id,
            user_name="",
            role=None,
            state="registration",
            scene="choose_side",
    ):
        self.players[user_id] = {
            "user_id": user_id,
            "user_name": user_name,
            "role": role,
            "state": state,
            "current_scene": scene,
            "inventory": [],
            "points": 0,
        }
        self.save_players()
        return self.players[user_id]

    def save_players(self):
        serializable = {str(uid): data for uid, data in self.players.items()}
        with open(self.players_file, "w", encoding="utf-8") as f:
            json.dump(serializable, f, ensure_ascii=False, indent=2)

    def get_player(self, user_id):
        return self.players.get(user_id)

    def out(self, text):
        return format_block(text, width=self.wrap_width)

    def get_help_text(self):
        return self.out(
            "Текстовый квест по миру «Ван Пис».\n"
            "Твои решения, собранные предметы и спутники влияют на выживание и концовку.\n\n"
            "Команды:\n"
            "  начать — начать путь или показать текущую сцену\n"
            "  статус — имя, путь, сцена, очки и инвентарь\n"
            "  помощь — описание игры и список команд\n"
            "  сброс  — удалить прогресс и начать заново\n"
            "  выход  — завершить текущий диалог\n"
            "Во время сцены вводи номер действия."
        )

    def get_status_text(self, player):
        inv = ", ".join(player["inventory"]) if player["inventory"] else "пусто"
        role_map = {
            "marine": "Морской пехотинец",
            "pirate": "Пират",
            None: "не выбран",
        }
        role_label = role_map.get(player.get("role"), player.get("role"))
        return self.out(
            f"Имя: {player['user_name'] or 'ещё не указано'}\n"
            f"Путь: {role_label}\n"
            f"Сцена: {player['current_scene']}\n"
            f"Очки: {player['points']}\n"
            f"Инвентарь и команда: {inv}"
        )

    def get_scene_choices(self, player):
        scene = player["current_scene"]
        inv = player["inventory"]

        if scene == "choose_side":
            return [
                ("pick_marine", "Начать как морской пехотинец"),
                ("pick_pirate", "Начать как пират"),
            ]

        # --- Ветка Морского Дозора ---
        if scene == "m_training":
            return [
                ("train_hard", "Выкладываться на тренировках до изнеможения"),
                ("train_normal", "Пройти курс в обычном темпе"),
            ]
        if scene == "m_prep":
            return [
                ("take_gun", "Взять ручную пушку со склада перед заданием"),
                ("take_medkit", "Взять походную аптечку и перевязочный набор"),
            ]
        if scene == "m_ambush":
            choices = []
            if "Ручная пушка" in inv:
                choices.append(
                    (
                        "call_backup",
                        "Выбить замок пушкой, вызвать подкрепление и съесть плод Ями Ями но Ми",
                    )
                )
            choices.append(
                (
                    "rush_to_fruit",
                    "Рвануть напролом сквозь огонь пиратов к дьявольскому плоду",
                )
            )
            choices.append(
                (
                    "cover_to_fruit",
                    "Укрыться за каменной колонной, подползти к ящику и съесть плод",
                )
            )
            return choices
        if scene == "m_voyage":
            return [
                ("train_on_ship", "Продолжать изнурительные тренировки на палубе"),
                ("rest_on_ship", "Отдыхать в каюте и восстанавливать силы"),
            ]
        if scene == "m_zephyr_offer":
            return [
                ("accept_zephyr", "Отправиться в Маринфорд в учебный лагерь Зефира"),
                ("decline_zephyr", "Отказаться и остаться на обычной службе"),
            ]

        # --- Ветка Пирата ---
        if scene == "p_gear":
            return [
                ("take_spyglass", "Взять подзорную трубу и морской компас"),
                ("take_pouch", "Взять тугой кошель с белли и запас провизии"),
            ]
        if scene == "p_swordsman":
            return [
                ("recruit_ren", "Позвать мечника Рена в команду"),
                ("skip_ren", "Отправиться в море без мечника"),
            ]
        if scene == "p_cook":
            return [
                ("recruit_marco", "Вступиться за кока Марко и позвать его на борт"),
                ("skip_marco", "Не вмешиваться и отплыть без кока"),
            ]
        if scene == "p_doctor":
            if "Кок Марко" in inv:
                return [
                    ("find_doctor_for_marco", "Найти в порту врача, чтобы спасти раненого Марко"),
                ]
            return [
                ("restock_island", "Пополнить запасы пресной воды и плыть дальше"),
            ]
        if scene == "p_navigator":
            return [
                ("recruit_kai", "Убедить навигатора Кая присоединиться к команде"),
                ("skip_kai", "Положиться на удачу и плыть без навигатора"),
            ]
        if scene == "p_sniper":
            return [
                ("recruit_tobi", "Пригласить стрелка Тоби на корабль"),
                ("skip_tobi", "Отправиться к Реверс Маунтин без стрелка"),
            ]
        if scene == "p_reverse_mountain":
            return [
                (
                    "cross_to_new_world",
                    "Направить корабль сквозь бурные течения к Новому Свету",
                ),
            ]

        return []

    def render_scene(self, player):
        scene = player["current_scene"]
        inv = player["inventory"]
        name = player["user_name"] or "новобранец"

        if scene == "choose_side":
            text = (
                "Логтаун замер под низким свинцовым небом, пахнущим солью, мокрым камнем и дымом факелов. "
                "Тысячи людей сбились на главной площади у эшафота, где через несколько секунд оборвётся жизнь "
                "человека, покорившего весь океан — Короля пиратов Гол Д. Роджера.\n\n"
                "Когда его последние слова раскатываются над площадью, толпа взрывается рёвом. "
                "В этот миг шестнадцатилетний юноша в толпе чувствует, как прежний мир трещит по швам, "
                "и понимает: с этой секунды его жизнь уже никогда не будет прежней. Кем ты станешь в эту новую эпоху?"
            )

        elif scene == "m_intro":
            text = (
                "Тебе шестнадцать лет, и ты стоишь в самом сердце Логтауна в момент казни Гол Д. Роджера. "
                "Вокруг ликуют и кричат, но ты смотришь на искажённые жадностью лица в толпе и испытываешь холодную тревогу. "
                "Ты ясно понимаешь: слова Короля пиратов поднимут в море тысячи новых банд, и большинство из них "
                "окажутся вовсе не теми людьми, кого хотел бы видеть сам Роджер.\n\n"
                "Они выйдут под чёрными флагами не ради свободы, верных товарищей, открытий и настоящих приключений. "
                "В море хлынут убийцы, грабители и насильники, для которых чужая жизнь не стоит и ломаного белли, "
                "а первыми под удар попадут мирные деревни и беззащитные люди.\n\n"
                "Сжав кулаки, ты разворачиваешься спиной к ревущей площади и уходишь в сторону каменного здания "
                "с флагом Морского Дозора. Внутри пахнет чернилами и сырой бумагой; пожилой офицер за столом "
                "отрывается от рапортов, внимательно оглядывает тебя с ног до головы и кладёт перед собой бланк:\n"
                "«Если решил встать между волками и мирными людьми — назови своё имя, парень»."
            )

        elif scene == "m_training":
            text = (
                f"Имя «{name}» ложится в учётную книгу гарнизона. С этого утра твоя жизнь превращается "
                "в бесконечный круг из подъёмов до рассвета, марш-бросков по мокрому песку, строевой муштры "
                "и спаррингов на деревянных мечах до сбитых в кровь костяшек.\n\n"
                "Инструкторы не жалеют новобранцев: после речи Роджера работы у Дозора стало втрое больше, "
                "и слабые отсеиваются уже в первую неделю. Как ты проведёшь месяцы базовой подготовки?"
            )

        elif scene == "m_prep":
            text = (
                f"Базовый курс позади, и ты получаешь первое настоящее боевое назначение, рядовой {name}. "
                "Разведка доложила, что в заброшенных портовых складах на окраине острова засела шайка головорезов, "
                "уже разграбившая два торговых судна.\n\n"
                "Перед выходом в оружейной комнате старшина разрешает взять один дополнительный комплект снаряжения. "
                "На стойке лежит тяжёлая ручная пушка, способная разнести стальной засов, а рядом — плотная "
                "походная аптечка с кровоостанавливающими жгутами и бинтами."
            )

        elif scene == "m_ambush":
            if "Ручная пушка" in inv:
                text = (
                    "Ночной рейд оборачивается ловушкой: пираты перекрывают выход из склада и зажимают ваш отряд "
                    "в узком каменном коридоре. Свистят пули, падают твои товарищи, а в соседней комнате за тяжёлой "
                    "железной дверью на старом замке стоит связной Дэн Дэн Муши.\n\n"
                    "Прямо у твоих ног из разбитого контрабандного ящика выкатывается странный тёмный плод "
                    "с причудливыми завитками — Ями Ями но Ми. Пиратов слишком много, и без этой пугающей силы "
                    "живым из засады уже не выбраться, но у тебя ещё есть секунды, чтобы выбить замок пушкой."
                )
            else:
                text = (
                    "Ночной рейд оборачивается ловушкой: пираты перекрывают выход из склада и зажимают ваш отряд "
                    "в узком каменном коридоре. Один за другим падают товарищи, а в соседней комнате за толстой "
                    "железной дверью слышно тревожное стрекотание Дэн Дэн Муши — но массивный замок не поддаётся ударам.\n\n"
                    "Из разбитого ящика у стены выкатывается странный тёмный плод — Ями Ями но Ми. "
                    "Окружённый со всех сторон, ты понимаешь, что единственный шанс победить пиратов и выжить — "
                    "добраться до этого плода и съесть его. Как ты будешь пробиваться к ящику?"
                )

        elif scene == "m_voyage":
            if "Вызвал подкрепление" in inv:
                rescue_text = (
                    "К счастью, сигнал бедствия через Дэн Дэн Муши дошёл вовремя. Когда сознание уже начинает гаснуть, "
                    "в проёме появляется широкая фигура вице-адмирала Гарпа — он успевает вытащить тебя и передать врачам."
                )
            else:
                rescue_text = (
                    "Вызвать подкрепление не удалось, и кровь уходила пугающе быстро. Лишь благодаря сохранившейся "
                    "походной аптечке ты сумел перетянуть глубокие раны жгутом и дотянуть до момента, когда на шум боя "
                    "подоспел патруль во главе с вице-адмиралом Гарпом."
                )

            text = (
                "Едва ты проглатываешь горькую мякоть Ями Ями но Ми, по телу прокатывается ледяная волна. "
                "Чёрная дымка вырывается из-под твоих ладоней, затягивая клинки, пули и самих нападавших в бездонную тьму. "
                "Через несколько минут всё стихает: пираты разгромлены, но ты остаёшься единственным выжившим "
                "на весь залитый кровью склад.\n\n"
                f"{rescue_text}\n\n"
                f"Теперь военный корабль Гарпа идёт на базу Дозора. Раны ещё ноют под свежими бинтами, "
                f"но внутри кипит злость на собственную слабость в том бою. Как ты проведёшь дни в плавании, {name}?"
            )

        elif scene == "m_zephyr_offer":
            text = (
                "Ранним утром на палубе, когда большинство матросов ещё спит, ты снова отрабатываешь удары "
                "и контроль новой силы, стиснув зубы от боли. За твоей спиной раздаётся тяжёлый шаг и хриплый смешок.\n\n"
                "Вице-адмирал Гарп скрещивает руки на груди и смотрит на тебя с неподдельным интересом. "
                "Увидев твоё упрямство после пережитой бойни, он предлагает перевести тебя в Маринфорд — "
                "в элитный учебный лагерь бывшего адмирала Зефира, где из упрямых новичков делают настоящих воинов."
            )

        elif scene == "m_ending_dead":
            inv_str = ", ".join(inv) if inv else "ничего"
            text = (
                "=== КОНЕЦ ИСТОРИИ: ГИБЕЛЬ НА СКЛАДЕ ===\n"
                "Сила Ями Ями но Ми позволила тебе раздавить пиратскую шайку в одиночку и остаться единственным "
                "уцелевшим в том коридоре. Но цена оказалась неподъёмной: вызвать помощь заранее не вышло, "
                "а перевязать глубокие раны оказалось нечем.\n\n"
                "Когда вице-адмирал Гарп с отрядом выбил двери склада, было уже слишком поздно — "
                "ты истёк кровью за несколько минут до прибытия подкрепления.\n\n"
                f"Итоговые очки: {player['points']} | Инвентарь: {inv_str}\n"
                "Напишите «начать» или «сброс», чтобы пройти историю заново."
            )

        elif scene == "m_ending_zephyr":
            inv_str = ", ".join(inv) if inv else "ничего"
            text = (
                "=== ФИНАЛ ПУТИ МОРСКОГО ПЕХОТИНЦА ===\n"
                "Ты без колебаний принимаешь предложение Гарпа. Военный корабль меняет курс, и вскоре на горизонте "
                "вырастают белые бастионы Маринфорда — места, где в учебном лагере Зефира тебя ждут самые жёсткие "
                "испытания, закалка воли и путь к вершинам Морского Дозора.\n\n"
                "Продолжение следует...\n\n"
                f"Итоговые очки: {player['points']} | Достижения и предметы: {inv_str}\n"
                "Напишите «начать» или «сброс», чтобы начать заново."
            )

        elif scene == "m_ending_regular":
            inv_str = ", ".join(inv) if inv else "ничего"
            text = (
                "=== ФИНАЛ ПУТИ МОРСКОГО ПЕХОТИНЦА ===\n"
                "Ты пережил страшную схватку на складе и твёрдо встал на ноги. "
                "Отказавшись от перевода в Маринфорд, ты остался нести службу в обычном гарнизоне, шаг за шагом "
                "защищая мирные острова от новой волны пиратов.\n\n"
                f"Итоговые очки: {player['points']} | Достижения и предметы: {inv_str}\n"
                "Напишите «начать» или «сброс», чтобы начать заново."
            )

        elif scene == "p_intro":
            text = (
                "Тебе шестнадцать лет, и в момент, когда Гол Д. Роджер бросает в толпу свои последние слова, "
                "ты чувствуешь, как от его ауры по спине пробегает дрожь восторга. Ни страха, ни сомнений — "
                "только невероятная тяга к свободе, неизведанным островам и горизонту, за которым прячутся величайшие тайны мира.\n\n"
                "Ты решаешь выйти в море, пройти через все океаны и собрать команду верных товарищей, "
                "для которых дружба и мечта дороже любого золота. У старого пирса знакомый корабел кивает "
                "на твою небольшую шхуну и с усмешкой спрашивает:\n"
                "«Под каким именем тебя запомнят моря, капитан?»"
            )

        elif scene == "p_gear":
            text = (
                f"Теперь это имя принадлежит морю, капитан {name}. Перед отплытием из Логтауна у тебя осталось "
                "немного средств, чтобы заглянуть в портовую лавку и взять одну по-настоящему полезную вещь в дорогу.\n\n"
                "На прилавке лежат старая подзорная труба с точным морским компасом и тяжёлый кожаный кошель "
                "с солидным запасом белли. Что заберёшь на борт?"
            )

        elif scene == "p_swordsman":
            text = (
                "Первый остров встречает тебя звоном стали и запахом пороха. На пустынном причале ты видишь "
                "высокого юношу с перевязанным плечом и двумя клинками на поясе — это Рен, бродячий мечник, "
                "который в одиночку отбился от местных головорезов, но остался без корабля и цели.\n\n"
                "Он смотрит прямо в глаза и оценивает, достоин ли ты вести за собой людей. "
                "Позовёшь Рена в свою команду?"
            )

        elif scene == "p_cook":
            text = (
                "На следующем острове, в шумном портовом трактире «Сытый краб», ты знакомишься с коком по имени Марко. "
                "Он мастерски управляется с ножами и сковородой, а его горячая похлёбка способна поставить на ноги "
                "даже после недельного шторма.\n\n"
                "Но прямо у выхода из трактира дорогу перегораживает шайка вооружённых пиратов, решивших забрать "
                "твою шхуну и припасы. Без надёжного бойца за спиной эта встреча может стать последней."
            )

        elif scene == "p_doctor":
            if "Кок Марко" in inv:
                text = (
                    "В стычке у трактира кок Марко прикрыл тебя от удара и получил глубокую резаную рану в плечо — "
                    "на борту начался жар, и тянуть больше нельзя. Ты срочно причалил к тихому зелёному острову, "
                    "чтобы отыскать хорошего врача и спасти товарища."
                )
            else:
                text = (
                    "Шхуна причаливает к тихому зелёному острову с небольшой рыбацкой бухтой. "
                    "На борту все целы, срочной нужды задерживаться в городе нет — можно быстро пополнить бочки "
                    "с пресной водой и двигаться дальше по курсу."
                )

        elif scene == "p_navigator":
            text = (
                "Погода на подходе к бурным водам меняется каждые полчаса: ветер рвёт паруса, а течения сбивают курс. "
                "В картографической лавке порта ты встречаешь Кая — спокойного и цепкого навигатора, "
                "который с одного взгляда на облака и карту течений предсказывает шторм за несколько часов.\n\n"
                "Без такого штурмана сунуться в смертельные потоки у конца океана — чистое безумие. "
                "Попробуешь пригласить Кая в команду?"
            )

        elif scene == "p_sniper":
            text = (
                "Перед самым выходом к великим течениям ты делаешь последнюю остановку у скалистого мыса. "
                "Там на высокой башне тренируется меткий стрелок Тоби, способный сбить чайку в полёте с трёхсот шагов "
                "и прикрыть высадку команды на любой враждебный берег.\n\n"
                "Тоби давно мечтает стать храбрым воином моря, но всё ещё колеблется перед решающим шагом. "
                "Предложишь ему место на борту?"
            )

        elif scene == "p_reverse_mountain":
            crew = [
                x
                for x in inv
                if x
                in (
                    "Мечник Рен",
                    "Кок Марко",
                    "Доктор Айрис",
                    "Навигатор Кай",
                    "Стрелок Тоби",
                )
            ]
            crew_str = ", ".join(crew) if crew else "только ты один"
            text = (
                f"Впереди, прорезая тучи, поднимается исполинская красная стена — Обратная гора, Реверс Маунтин. "
                f"Вода здесь с рёвом устремляется вверх по каменным каналам, открывая путь к великим морям и Новому Свету.\n\n"
                f"На палубе рядом с тобой: {crew_str}. "
                "Сейчас от мастерства штурмана и слаженности всей команды зависит, выдержит ли корабль этот безумный переход."
            )

        elif scene == "p_ending_dead_pirates":
            inv_str = ", ".join(inv) if inv else "ничего"
            text = (
                "=== КОНЕЦ ИСТОРИИ: ГИБЕЛЬ В ПОРТОВОЙ СТЫЧКЕ ===\n"
                "Ты попытался вступить в бой с вооружёнными пиратами у трактира, но на палубе не оказалось мечника, "
                "способного принять удар на себя и прикрыть спину. Численный перевес оказался слишком велик: "
                "вспышка клинков оборвала твоё путешествие на самом старте.\n\n"
                f"Итоговые очки: {player['points']} | Инвентарь: {inv_str}\n"
                "Напишите «начать» или «сброс», чтобы начать заново."
            )

        elif scene == "p_ending_dead_storm":
            inv_str = ", ".join(inv) if inv else "ничего"
            text = (
                "=== КОНЕЦ ИСТОРИИ: ПОГИБШИЕ В БУРНЫХ ТЕЧЕНИЯХ ===\n"
                "Без опытного навигатора на борту корабль не смог поймать нужное течение у подножия Обратной горы. "
                "Гигантский водоворот развернул шхуну поперёк волны и швырнул на острые скалы.\n\n"
                "Океан не прощает беспечности при переходе к Новым морям — твоя команда погибла в шторме.\n\n"
                f"Итоговые очки: {player['points']} | Инвентарь и команда: {inv_str}\n"
                "Напишите «начать» или «сброс», чтобы пройти историю заново."
            )

        elif scene == "p_ending_damaged_ship":
            inv_str = ", ".join(inv) if inv else "ничего"
            text = (
                "=== ФИНАЛ ПУТИ ПИРАТА: ТЯЖЁЛАЯ ПЕРЕПРАВА ===\n"
                "Навигатор Кай сумел удержать штурвал и вывел команду живой сквозь бешеные течения Обратной горы. "
                "Однако без подзорной трубы и точного компаса в плотном тумане шхуна задела подводные рифы: "
                "обшивка треснула, мачта надломилась, и судно еле дотянуло до первого причала по ту сторону горы.\n\n"
                "Вся команда уцелела, но теперь у входа в новые моря вам предстоит в срочном порядке искать "
                "новый корабль, чтобы продолжить путь к Новому Свету.\n\n"
                "Продолжение следует...\n\n"
                f"Итоговые очки: {player['points']} | Команда и снаряжение: {inv_str}\n"
                "Напишите «начать» или «сброс», чтобы начать заново."
            )

        elif scene == "p_ending_alive":
            inv_str = ", ".join(inv) if inv else "ничего"
            text = (
                "=== ФИНАЛ ПУТИ ПИРАТА ===\n"
                "Сверяясь с точным компасом и высматривая скалы в подзорную трубу, навигатор Кай безупречно "
                "проводит шхуну по восходящему потоку Обратной горы! Корабль проходит опасный канал без единой "
                "пробоины, а на палубе стоят верные товарищи, готовые к любым испытаниям Нового Света.\n\n"
                "Продолжение следует...\n\n"
                f"Итоговые очки: {player['points']} | Команда и снаряжение: {inv_str}\n"
                "Напишите «начать» или «сброс», чтобы начать заново."
            )

        else:
            player["current_scene"] = "choose_side"
            self.save_players()
            return self.render_scene(player)

        choices = self.get_scene_choices(player)
        if choices:
            lines = [text, "", "Доступные действия:"]
            for idx, (_, label) in enumerate(choices, start=1):
                lines.append(f"  {idx}. {label}")
            return self.out("\n".join(lines))

        return self.out(text)

    def apply_action(self, player, action_code):
        scene = player["current_scene"]
        inv = player["inventory"]

        if scene == "choose_side":
            if action_code == "pick_marine":
                player["role"] = "marine"
                player["state"] = "entering_name"
                player["current_scene"] = "m_intro"
                player["inventory"] = []
                player["points"] = 0
                self.save_players()
                return [self.render_scene(player)]
            if action_code == "pick_pirate":
                player["role"] = "pirate"
                player["state"] = "entering_name"
                player["current_scene"] = "p_intro"
                player["inventory"] = []
                player["points"] = 0
                self.save_players()
                return [self.render_scene(player)]

        elif scene == "m_training":
            if action_code == "train_hard":
                if "Закалка тренировок" not in inv:
                    inv.append("Закалка тренировок")
                player["points"] += 15
                player["current_scene"] = "m_prep"
                self.save_players()
                return [
                    self.out("Ты выдержал самые тяжёлые тренировки и окреп духом (+15 очков)."),
                    self.render_scene(player),
                ]
            if action_code == "train_normal":
                player["points"] += 5
                player["current_scene"] = "m_prep"
                self.save_players()
                return [
                    self.out("Ты прошёл базовый курс подготовки Дозора (+5 очков)."),
                    self.render_scene(player),
                ]

        elif scene == "m_prep":
            if action_code == "take_gun":
                if "Ручная пушка" not in inv:
                    inv.append("Ручная пушка")
                player["points"] += 10
                player["current_scene"] = "m_ambush"
                self.save_players()
                return [
                    self.out("Ты забрал со склада ручную пушку (+10 очков)."),
                    self.render_scene(player),
                ]
            if action_code == "take_medkit":
                if "Походная аптечка" not in inv:
                    inv.append("Походная аптечка")
                player["points"] += 10
                player["current_scene"] = "m_ambush"
                self.save_players()
                return [
                    self.out("Ты взял походную аптечку и закрепил её на поясе (+10 очков)."),
                    self.render_scene(player),
                ]

        elif scene == "m_ambush":
            if action_code == "call_backup" and "Ручная пушка" in inv:
                if "Вызвал подкрепление" not in inv:
                    inv.append("Вызвал подкрепление")
                if "Ями Ями но Ми" not in inv:
                    inv.append("Ями Ями но Ми")
                player["points"] += 25
                player["current_scene"] = "m_voyage"
                self.save_players()
                return [
                    self.out(
                        "Оглушительный выстрел сносит замок, ты успеваешь передать координаты по Дэн Дэн Муши, "
                        "а затем проглатываешь Ями Ями но Ми и в одиночку сокрушаешь пиратов (+25 очков)."
                    ),
                    self.render_scene(player),
                ]

            if action_code == "rush_to_fruit":
                if "Ями Ями но Ми" not in inv:
                    inv.append("Ями Ями но Ми")
                lost_medkit = False
                if "Походная аптечка" in inv:
                    inv.remove("Походная аптечка")
                    lost_medkit = True
                player["points"] -= 10
                player["current_scene"] = "m_ending_dead"
                self.save_players()
                msg = (
                    "Ты рванул напролом под плотным огнём — пулей сорвало ремень, и походная аптечка потерялась в темноте. "
                    "Ты съел Ями Ями но Ми и добил пиратов, но остановить кровь оказалось нечем (-10 очков)."
                    if lost_medkit
                    else "Ты рванул напролом, съел Ями Ями но Ми и добил пиратов, но без аптечки и помощи раны оказались смертельными (-10 очков)."
                )
                return [self.out(msg), self.render_scene(player)]

            if action_code == "cover_to_fruit":
                if "Ями Ями но Ми" not in inv:
                    inv.append("Ями Ями но Ми")
                if "Походная аптечка" in inv:
                    player["points"] += 20
                    player["current_scene"] = "m_voyage"
                    self.save_players()
                    return [
                        self.out(
                            "Укрывшись за колонной, ты сберёг походную аптечку и добрался до Ями Ями но Ми. "
                            "Разгромив пиратов, ты перевязал раны жгутом и дождался помощи (+20 очков)!"
                        ),
                        self.render_scene(player),
                    ]
                player["points"] -= 10
                player["current_scene"] = "m_ending_dead"
                self.save_players()
                return [
                    self.out(
                        "Ты добрался до Ями Ями но Ми и победил пиратов, но аптечки с собой не было, "
                        "а подкрепление никто не вызвал — раны оказались смертельными (-10 очков)."
                    ),
                    self.render_scene(player),
                ]

        elif scene == "m_voyage":
            if action_code == "train_on_ship":
                if "Тренировался на корабле" not in inv:
                    inv.append("Тренировался на корабле")
                player["points"] += 15
                player["current_scene"] = "m_zephyr_offer"
                self.save_players()
                return [
                    self.out("Ты не давал себе поблажек ни на день, и это не укрылось от взгляда Гарпа (+15 очков)."),
                    self.render_scene(player),
                ]
            if action_code == "rest_on_ship":
                player["points"] += 5
                player["current_scene"] = "m_ending_regular"
                self.save_players()
                return [
                    self.out("Ты спокойно восстановил силы по пути на базу (+5 очков)."),
                    self.render_scene(player),
                ]

        elif scene == "m_zephyr_offer":
            if action_code == "accept_zephyr":
                if "Лагерь Зефира" not in inv:
                    inv.append("Лагерь Зефира")
                player["points"] += 25
                player["current_scene"] = "m_ending_zephyr"
                self.save_players()
                return [
                    self.out("Ты выбрал путь в Маринфорд под начало Зефира (+25 очков)."),
                    self.render_scene(player),
                ]
            if action_code == "decline_zephyr":
                player["points"] += 5
                player["current_scene"] = "m_ending_regular"
                self.save_players()
                return [
                    self.out("Ты остался в обычном подразделении Дозора (+5 очков)."),
                    self.render_scene(player),
                ]

        elif scene == "p_gear":
            if action_code == "take_spyglass":
                if "Подзорная труба и компас" not in inv:
                    inv.append("Подзорная труба и компас")
                player["points"] += 10
                player["current_scene"] = "p_swordsman"
                self.save_players()
                return [
                    self.out("Ты взял подзорную трубу и морской компас (+10 очков)."),
                    self.render_scene(player),
                ]
            if action_code == "take_pouch":
                if "Кошель с белли" not in inv:
                    inv.append("Кошель с белли")
                player["points"] += 10
                player["current_scene"] = "p_swordsman"
                self.save_players()
                return [
                    self.out("Ты забрал тугой кошель с белли (+10 очков)."),
                    self.render_scene(player),
                ]

        elif scene == "p_swordsman":
            if action_code == "recruit_ren":
                if "Мечник Рен" not in inv:
                    inv.append("Мечник Рен")
                player["points"] += 15
                player["current_scene"] = "p_cook"
                self.save_players()
                return [
                    self.out("Мечник Рен поднялся на борт и стал твоим первым товарищем (+15 очков)."),
                    self.render_scene(player),
                ]
            if action_code == "skip_ren":
                player["current_scene"] = "p_cook"
                self.save_players()
                return [
                    self.out("Ты вышел в море без мечника."),
                    self.render_scene(player),
                ]

        elif scene == "p_cook":
            if action_code == "recruit_marco":
                if "Мечник Рен" not in inv:
                    player["points"] -= 15
                    player["current_scene"] = "p_ending_dead_pirates"
                    self.save_players()
                    return [
                        self.out("Без мечника в команде отбиться от шайки пиратов у трактира не удалось (-15 очков)."),
                        self.render_scene(player),
                    ]
                if "Кок Марко" not in inv:
                    inv.append("Кок Марко")
                player["points"] += 15
                player["current_scene"] = "p_doctor"
                self.save_players()
                return [
                    self.out(
                        "Рен прикрыл тебя в схватке и разогнал пиратов, но Марко успел получить тяжёлое ранение плеча. "
                        "Теперь он в твоей команде, и ему срочно нужен хороший врач (+15 очков)."
                    ),
                    self.render_scene(player),
                ]
            if action_code == "skip_marco":
                player["current_scene"] = "p_doctor"
                self.save_players()
                return [
                    self.out("Ты тихо увёл корабль из гавани, оставив кока Марко на берегу."),
                    self.render_scene(player),
                ]

        elif scene == "p_doctor":
            if action_code == "find_doctor_for_marco" and "Кок Марко" in inv:
                if "Кошель с белли" in inv:
                    inv.remove("Кошель с белли")
                    if "Доктор Айрис" not in inv:
                        inv.append("Доктор Айрис")
                    player["points"] += 20
                    player["current_scene"] = "p_navigator"
                    self.save_players()
                    return [
                        self.out(
                            "В портовой лечебнице ты знакомишься с толковым доктором Айрис. Она мастерски зашивает рану Марко, "
                            "а когда ты предлагаешь ей щедрую плату из своего кошеля с белли, Айрис соглашается "
                            "стать судовым врачом вашей команды (+20 очков)!"
                        ),
                        self.render_scene(player),
                    ]
                player["points"] += 5
                player["current_scene"] = "p_navigator"
                self.save_players()
                return [
                    self.out(
                        "Доктор Айрис осмотрела раненого Марко и помогла остановить жар, но когда дело дошло до "
                        "дальнего плавания, предложила пойти с вами только за хорошую плату на редкие лекарства. "
                        "Лишних белли у тебя не оказалось, поэтому Айрис осталась на острове (+5 очков)."
                    ),
                    self.render_scene(player),
                ]

            if action_code == "restock_island":
                player["current_scene"] = "p_navigator"
                self.save_players()
                return [
                    self.out("Вы пополнили запасы пресной воды и провизии в порту и снова подняли паруса."),
                    self.render_scene(player),
                ]

        elif scene == "p_navigator":
            if action_code == "recruit_kai":
                if "Навигатор Кай" not in inv:
                    inv.append("Навигатор Кай")
                bonus = 20 if "Подзорная труба и компас" in inv else 15
                player["points"] += bonus
                player["current_scene"] = "p_sniper"
                self.save_players()
                note = (
                    "Кай особенно оценил твои подзорную трубу и компас!"
                    if "Подзорная труба и компас" in inv
                    else "Кай разложил карты на столе и взял курс в свои руки."
                )
                return [
                    self.out(f"Навигатор Кай вступил в команду (+{bonus} очков). {note}"),
                    self.render_scene(player),
                ]
            if action_code == "skip_kai":
                player["current_scene"] = "p_sniper"
                self.save_players()
                return [
                    self.out("Ты отправился к концу океана без профессионального навигатора."),
                    self.render_scene(player),
                ]

        elif scene == "p_sniper":
            if action_code == "recruit_tobi":
                if "Стрелок Тоби" not in inv:
                    inv.append("Стрелок Тоби")
                player["points"] += 15
                player["current_scene"] = "p_reverse_mountain"
                self.save_players()
                return [
                    self.out("Стрелок Тоби перепрыгнул на палубу и занял место на мачте (+15 очков)."),
                    self.render_scene(player),
                ]
            if action_code == "skip_tobi":
                player["current_scene"] = "p_reverse_mountain"
                self.save_players()
                return [
                    self.out("Ты поднял паруса и двинулся к Обратной горе без стрелка."),
                    self.render_scene(player),
                ]

        elif scene == "p_reverse_mountain":
            if action_code == "cross_to_new_world":
                if "Навигатор Кай" not in inv:
                    player["points"] -= 20
                    player["current_scene"] = "p_ending_dead_storm"
                    self.save_players()
                    return [
                        self.out("Без навигатора удержать штурвал в бешеном водовороте оказалось невозможно (-20 очков)."),
                        self.render_scene(player),
                    ]
                if "Подзорная труба и компас" not in inv:
                    player["points"] += 10
                    player["current_scene"] = "p_ending_damaged_ship"
                    self.save_players()
                    return [
                        self.out(
                            "Кай вывел команду из водоворота, но без точного компаса и подзорной трубы шхуна "
                            "сильно пострадала о подводные камни (+10 очков)."
                        ),
                        self.render_scene(player),
                    ]
                player["points"] += 25
                player["current_scene"] = "p_ending_alive"
                self.save_players()
                return [
                    self.out("Навигатор Кай точно вывел шхуну на гребень течения без единой царапины (+25 очков)!"),
                    self.render_scene(player),
                ]

        return None

    def handle_input(self, user_id, raw_text, action_code=None):
        clean = " ".join((raw_text or "").strip().lower().split())

        if clean == "помощь":
            return [self.get_help_text()]

        if clean == "выход":
            player = self.get_player(user_id)
            if player and player["state"] == "confirm_reset":
                player["state"] = "playing"
                self.save_players()
            return [self.out("Диалог завершён.")]

        player = self.get_player(user_id)

        if clean == "начать":
            if player is None or player.get("current_scene") in ENDING_SCENES:
                self.create_player(
                    user_id=user_id,
                    user_name="",
                    role=None,
                    state="choosing_role",
                    scene="choose_side",
                )
                return [self.render_scene(self.players[user_id])]

            if player["state"] == "entering_name":
                return [self.render_scene(player)]

            if player["state"] == "confirm_reset":
                player["state"] = "playing"
                self.save_players()

            return [self.render_scene(player)]

        if clean == "статус":
            if player is None:
                return [self.out("Сначала введите «начать».")]
            return [self.get_status_text(player)]

        if clean == "сброс":
            if player is None:
                return [self.out("Прогресс пока не создан. Напишите «начать».")]
            player["state"] = "confirm_reset"
            self.save_players()
            return [self.out("Сбросить прогресс? Напишите «да» или «нет».")]

        if player is None:
            return [self.out("Напишите «начать» для старта или «помощь» для списка команд.")]

        if player["state"] == "entering_name":
            chosen_name = " ".join((raw_text or "").strip().split())
            if not chosen_name:
                return [self.out("Имя не должно быть пустым. Напишите имя персонажа:")]
            player["user_name"] = chosen_name
            player["state"] = "playing"
            player["inventory"] = []
            player["points"] = 0
            if player["role"] == "marine":
                player["current_scene"] = "m_training"
            else:
                player["current_scene"] = "p_gear"
            self.save_players()
            return [self.out(f"Имя записано: {chosen_name}."), self.render_scene(player)]

        if player["state"] == "confirm_reset":
            if action_code == "confirm_reset" or clean in ("да", "подтверждаю", "сбросить"):
                self.create_player(
                    user_id=user_id,
                    user_name="",
                    role=None,
                    state="choosing_role",
                    scene="choose_side",
                )
                return [self.out("Прогресс сброшен."), self.render_scene(self.players[user_id])]
            if action_code == "cancel_reset" or clean in ("нет", "отмена", "отменить"):
                player["state"] = "playing"
                self.save_players()
                return [self.out("Сброс отменён."), self.render_scene(player)]
            return [self.out("Напишите «да» для сброса или «нет» для отмены.")]

        if player["state"] in ("choosing_role", "playing"):
            choices = self.get_scene_choices(player)
            selected_action = action_code

            if selected_action is None and clean.isdigit():
                idx = int(clean) - 1
                if 0 <= idx < len(choices):
                    selected_action = choices[idx][0]

            if selected_action is None:
                for code, _ in choices:
                    if clean == code.lower():
                        selected_action = code
                        break

            if selected_action:
                res = self.apply_action(player, selected_action)
                if res:
                    return res

            return [
                self.out(
                    "Не понял выбор. Введите номер действия или команду («статус», «помощь», «сброс», «выход»)."
                ),
                self.render_scene(player),
            ]

        return [self.out("Неизвестное состояние.")]