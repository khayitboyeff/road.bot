"""Run with: python bot/payment_bot.py

The bot only processes approval buttons sent to ADMIN_TG_ID. It never stores
receipts, passwords, card data, or API secrets in SQLite or chat messages.
"""
import asyncio
import json
from urllib.request import Request, urlopen

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, Message, ReplyKeyboardMarkup

try:
    from .config import ADMIN_TG_ID, API_BASE_URL, BOT_API_SECRET, TG_BOT_TOKEN, validate
except ImportError:
    from config import ADMIN_TG_ID, API_BASE_URL, BOT_API_SECRET, TG_BOT_TOKEN, validate

dp = Dispatcher()


class PromoState(StatesGroup):
    waiting_for_percent = State()


def decide_payment(order_code: str, decision: str) -> None:
    body = json.dumps({'order_code': order_code, 'decision': decision}).encode('utf-8')
    request = Request(
        f'{API_BASE_URL}/api/payments/bot-decision',
        data=body,
        headers={'Content-Type': 'application/json', 'X-Bot-Secret': BOT_API_SECRET},
        method='POST',
    )
    with urlopen(request, timeout=12) as response:
        if response.status != 200:
            raise RuntimeError('Backend rejected payment decision')


def create_promo(discount_percent: int) -> dict:
    body = json.dumps({'discount_percent': discount_percent}).encode('utf-8')
    request = Request(f'{API_BASE_URL}/api/payments/bot-create-promo', data=body, headers={'Content-Type': 'application/json', 'X-Bot-Secret': BOT_API_SECRET}, method='POST')
    with urlopen(request, timeout=12) as response:
        if response.status != 200: raise RuntimeError('Backend rejected promo creation')
        return json.loads(response.read().decode('utf-8'))


def approved_subscriptions() -> list[dict]:
    request = Request(
        f'{API_BASE_URL}/api/payments/bot-approved',
        headers={'X-Bot-Secret': BOT_API_SECRET},
        method='GET',
    )
    with urlopen(request, timeout=12) as response:
        if response.status != 200:
            raise RuntimeError('Backend rejected subscription list request')
        return json.loads(response.read().decode('utf-8')).get('subscriptions', [])


@dp.message(CommandStart())
async def start(message: Message) -> None:
    if message.from_user and message.from_user.id == ADMIN_TG_ID:
        await message.answer('CyberRoadmap to‘lov boshqaruvi.', reply_markup=admin_keyboard())
    else:
        await message.answer('CyberRoadmap to‘lov tasdiqlash boti ishga tayyor.')


def promo_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text='🎟 10% promokod yaratish', callback_data='promo:10'),
            InlineKeyboardButton(text='🎟 20% promokod yaratish', callback_data='promo:20'),
        ],
        [InlineKeyboardButton(text='✍️ Foizni o‘zim belgilayman', callback_data='promo:custom')],
    ])


def admin_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[
            KeyboardButton(text='📋 Obuna olganlar'),
            KeyboardButton(text='🎟 Promokod'),
        ]],
        resize_keyboard=True,
    )


@dp.message(Command('promo'))
async def promo_menu(message: Message) -> None:
    if not message.from_user or message.from_user.id != ADMIN_TG_ID:
        return
    await message.answer('Chegirma miqdorini tanlang:', reply_markup=promo_keyboard())


@dp.message(F.text == '🎟 Promokod')
async def promo_button(message: Message) -> None:
    if not message.from_user or message.from_user.id != ADMIN_TG_ID:
        return
    await message.answer('Chegirma miqdorini tanlang:', reply_markup=promo_keyboard())


@dp.callback_query(F.data == 'promo:custom')
async def promo_custom_start(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.from_user.id != ADMIN_TG_ID:
        await callback.answer('Bu tugma faqat administrator uchun.', show_alert=True)
        return
    await state.set_state(PromoState.waiting_for_percent)
    await callback.answer()
    if callback.message:
        await callback.message.answer('Chegirma foizini yuboring (1 dan 90 gacha). Masalan: <code>15</code>', parse_mode='HTML')


@dp.message(PromoState.waiting_for_percent)
async def promo_custom_percent(message: Message, state: FSMContext) -> None:
    if not message.from_user or message.from_user.id != ADMIN_TG_ID:
        return
    try:
        percent = int((message.text or '').strip())
        if not 1 <= percent <= 90:
            raise ValueError
    except ValueError:
        await message.answer('Noto‘g‘ri qiymat. 1 dan 90 gacha butun son yuboring.')
        return
    try:
        result = await asyncio.to_thread(create_promo, percent)
    except Exception:
        await message.answer('Promokod yaratilmadi. Backend ishlayotganini tekshiring.')
        return
    await state.clear()
    await message.answer(
        f"🎟 Yangi promokod: <code>{result['code']}</code>\n"
        f"Chegirma: {result['discount_percent']}%\n"
        'Uni checkout oynasidagi chegirma kodi maydoniga kiriting.',
        parse_mode='HTML',
    )


@dp.message(F.text == '📋 Obuna olganlar')
async def subscriptions_button(message: Message) -> None:
    if not message.from_user or message.from_user.id != ADMIN_TG_ID:
        return
    try:
        subscriptions = await asyncio.to_thread(approved_subscriptions)
    except Exception:
        await message.answer('Obunalar ro‘yxatini olib bo‘lmadi. Backend ishlayotganini tekshiring.')
        return
    if not subscriptions:
        await message.answer('Hozircha tasdiqlangan obuna yo‘q.')
        return
    lines = ['📋 <b>Faollashtirilgan obunalar</b>']
    for item in subscriptions:
        username = f"@{item['username']}" if item.get('username') else 'username yo‘q'
        name = item.get('ism') or 'Foydalanuvchi'
        lines.append(
            f"\n• <b>{name}</b> ({username})\n"
            f"  {item['plan_name']} · {item['final_amount']:,} so‘m\n"
            f"  #{item['order_code']} · amal qiladi: {item.get('subscription_expires_at') or '—'}"
        )
    await message.answer('\n'.join(lines), parse_mode='HTML')


@dp.callback_query(F.data.startswith('promo:'))
async def promo_create(callback: CallbackQuery) -> None:
    if callback.from_user.id != ADMIN_TG_ID:
        await callback.answer('Bu tugma faqat administrator uchun.', show_alert=True); return
    try:
        result = await asyncio.to_thread(create_promo, int(callback.data.split(':', 1)[1]))
    except Exception:
        await callback.answer('Promokod yaratilmadi. Backend ishlayotganini tekshiring.', show_alert=True); return
    await callback.answer('Promokod yaratildi')
    if callback.message:
        await callback.message.answer(f"🎟 Yangi promokod: <code>{result['code']}</code>\nChegirma: {result['discount_percent']}%\nUni checkout oynasidagi chegirma kodi maydoniga kiriting.", parse_mode='HTML')


@dp.callback_query(F.data.startswith(('approve:', 'reject:')))
async def payment_decision(callback: CallbackQuery) -> None:
    if callback.from_user.id != ADMIN_TG_ID:
        await callback.answer('Bu tugma faqat administrator uchun.', show_alert=True)
        return
    action, order_code = callback.data.split(':', 1)
    decision = 'approved' if action == 'approve' else 'rejected'
    try:
        await asyncio.to_thread(decide_payment, order_code, decision)
    except Exception:
        await callback.answer('Backend bilan bog‘lanib bo‘lmadi. Keyinroq qayta urinib ko‘ring.', show_alert=True)
        return
    text = '✅ TASDIQLANDI — tarif faollashtirildi.' if decision == 'approved' else '❌ RAD ETILDI.'
    await callback.answer('Bajarildi')
    if callback.message:
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.message.answer(f'{text}\nBuyurtma: #{order_code}')


async def main() -> None:
    validate()
    bot = Bot(TG_BOT_TOKEN)
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
