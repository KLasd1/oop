import json
import random

import vk_api
from vk_api.bot_longpoll import VkBotEventType, VkBotLongPoll
from vk_api.keyboard import VkKeyboard, VkKeyboardColor

from вк_секрет import GROUP_ID, VK_TOKEN
from сюжет import ENDING_SCENES, QuestGame

vk_session = vk_api.VkApi(token=VK_TOKEN)
vk = vk_session.get_api()
longpoll = VkBotLongPoll(vk_session, GROUP_ID)

game = QuestGame(wrap_width=None)


def send_message(peer_id, text, keyboard=None):
    params = {
        "peer_id": peer_id,
        "message": text,
        "random_id": random.randint(1, 2**31 - 1),
    }
    if keyboard is not None:
        params["keyboard"] = keyboard.get_keyboard()
    vk.messages.send(**params)


def get_main_menu_keyboard():
    kb = VkKeyboard(one_time=False)
    kb.add_button("Начать", color=VkKeyboardColor.PRIMARY)
    kb.add_button("Статус", color=VkKeyboardColor.SECONDARY)
    kb.add_line()
    kb.add_button("Помощь", color=VkKeyboardColor.SECONDARY)
    kb.add_button("Выход", color=VkKeyboardColor.NEGATIVE)
    return kb


def get_empty_keyboard():
    return VkKeyboard.get_empty_keyboard()


def parse_payload(raw_payload):
    if not raw_payload:
        return None
    if isinstance(raw_payload, dict):
        return raw_payload
    try:
        parsed = json.loads(raw_payload)
        return parsed if isinstance(parsed, dict) else None
    except (json.JSONDecodeError, TypeError):
        return None


def build_scene_keyboard(player):
    if player is None:
        return None

    state = player.get("state")
    scene = player.get("current_scene")

    if state == "reset_confirm":
        kb = VkKeyboard(inline=True)
        kb.add_button(
            "Да, сбросить",
            color=VkKeyboardColor.NEGATIVE,
            payload={"action": "confirm_reset"},
        )
        kb.add_button(
            "Отмена",
            color=VkKeyboardColor.SECONDARY,
            payload={"action": "cancel_reset"},
        )
        return kb

    if state == "registration" or scene in ENDING_SCENES:
        return None

    choices = game.get_scene_choices(player)
    if not choices:
        return None

    kb = VkKeyboard(inline=True)
    for idx, (action_code, label) in enumerate(choices):
        if idx > 0:
            kb.add_line()
        short_label = label if len(label) <= 40 else label[:37] + "..."
        kb.add_button(
            short_label,
            color=VkKeyboardColor.PRIMARY,
            payload={"action": action_code},
        )
    return kb


def show_scene(peer_id, player, with_menu=False):
    text = game.render_scene(player)
    inline_kb = build_scene_keyboard(player)
    if with_menu:
        send_message(peer_id, text, keyboard=get_main_menu_keyboard())
        if inline_kb is not None:
            send_message(peer_id, "Выберите действие:", keyboard=inline_kb)
    else:
        send_message(peer_id, text, keyboard=inline_kb)


def process_message(peer_id, user_id, text, payload=None):
    clean = " ".join((text or "").strip().lower().split())
    payload_data = parse_payload(payload)
    action_code = payload_data.get("action") if payload_data else None

    if clean == "сброс":
        responses = game.handle_input(user_id, text, action_code=action_code)
        kb = VkKeyboard(inline=True)
        kb.add_button(
            "Да, сбросить",
            color=VkKeyboardColor.NEGATIVE,
            payload={"action": "confirm_reset"},
        )
        kb.add_button(
            "Отмена",
            color=VkKeyboardColor.SECONDARY,
            payload={"action": "cancel_reset"},
        )
        for i, part in enumerate(responses):
            is_last = i == len(responses) - 1
            send_message(peer_id, part, keyboard=kb if is_last else None)
        return

    if clean == "меню":
        send_message(peer_id, "Главное меню:", keyboard=get_main_menu_keyboard())
        return

    if clean == "выход":
        responses = game.handle_input(user_id, text, action_code=action_code)
        for part in responses:
            send_message(peer_id, part, keyboard=get_empty_keyboard())
        return

    prev_player = game.get_player(user_id)
    was_registering = bool(prev_player and prev_player.get("state") == "registration")

    responses = game.handle_input(user_id, text, action_code=action_code)
    player = game.get_player(user_id)

    if clean == "начать" or (was_registering and player and player.get("state") == "playing"):
        for part in responses[:-1]:
            send_message(peer_id, part)
        if responses:
            send_message(peer_id, responses[-1], keyboard=get_main_menu_keyboard())
        inline_kb = build_scene_keyboard(player)
        if inline_kb is not None:
            send_message(peer_id, "Доступные действия:", keyboard=inline_kb)
        return

    kb = build_scene_keyboard(player) if clean not in ("статус", "помощь") else None
    for i, part in enumerate(responses):
        is_last = i == len(responses) - 1
        send_message(peer_id, part, keyboard=kb if is_last else None)


def main():
    game.load_players()
    print("VK-бот запущен...")
    for event in longpoll.listen():
        if event.type == VkBotEventType.MESSAGE_NEW:
            msg = event.object.message
            peer_id = msg.get("peer_id")
            user_id = msg.get("from_id")
            text = msg.get("text", "")
            payload = msg.get("payload")
            if peer_id and user_id:
                process_message(peer_id, user_id, text, payload=payload)


if __name__ == "__main__":
    main()