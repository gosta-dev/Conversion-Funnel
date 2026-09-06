from aiogram import Bot, Dispatcher, F
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, KeyboardButton, ReplyKeyboardMarkup
from aiogram.filters import Command
import asyncio
import sqlite3
count_ad = 0
name = ''
passwd = ''
conn = sqlite3.connect('bot.db')
cur = conn.cursor()
cur.execute('''CREATE TABLE IF NOT EXISTS bot (
    film TEXT,
    code TEXT
)''')
cur.execute('''CREATE TABLE IF NOT EXISTS admin (
    name TEXT,
    passwd TEXT,
    username_now TEXT
)''')
try:
    admin = open('add_admin.txt', 'r', encoding='utf-8').read().splitlines()
    cur.execute('INSERT INTO admin (name, passwd) VALUES (?, ?)', (admin[0], admin[1]))
    open('add_admin.txt', 'w', encoding='utf-8').write('')
except:
    pass
conn.commit()
conn.close()
TOKEN = open('token.txt', 'r', encoding='utf-8').read().splitlines()[0]
bot = Bot(token=TOKEN)
dp = Dispatcher()

class FSM_Bot(StatesGroup):
    enter_code = State()

class AdminInto(StatesGroup):
    passwd = State()

class AddFilm(StatesGroup):
    film = State()
    code = State()

class DeleteFilm(StatesGroup):
    code = State()

class Search(StatesGroup):
    choice = State()
    if_name = State()
    if_code = State()

class Keyboards():
    AdminKeyboard = ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text='Добавить фильм')],
        [KeyboardButton(text='Удалить фильм')], [KeyboardButton(text='Посмотреть все фильмы')],
        [KeyboardButton(text='Найти фильм по названию/коду')], [KeyboardButton(text='Рефералы/реклама(в разработке)')]
    ], resize_keyboard=True)

    UserKeyboard = ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text='Найти фильм')]
    ], resize_keyboard=True)

    AdminSearchChoice = ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text='По названию')], [KeyboardButton(text='По коду')]
    ], resize_keyboard=True)

    CancelKeyboard = ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text='Отмена')]
    ], resize_keyboard=True)
async def main():
    await dp.start_polling(bot)
#РАБОЧАЯ ЧАСТЬ ПРОГРАММЫ
@dp.message(Command('start'))
async def start(message: Message, state: FSMContext):
    await bot.send_message(message.chat.id, '''Привет, я помогу тебе найти фильм который ты ищешь! Используй кнопки снизу для навигации''', reply_markup=Keyboards.UserKeyboard)
    open('log.txt', 'a', encoding='utf-8').write(message.text + ' @' +message.from_user.username + '\n')
    print('написал ' + message.from_user.username + '\n')

@dp.message(FSM_Bot.enter_code)
async def enter_code(message: Message, state: FSMContext):
    await state.update_data(enter_code = message.text)
    data = await state.get_data()
    conn = sqlite3.connect('bot.db')
    cur = conn.cursor()
    cur.execute('SELECT film FROM bot WHERE code = ?', (message.text, ))
    data = cur.fetchall()
    if data != []:
        await bot.send_message(message.chat.id, 'Название фильма: ' + str(data)[3:-4])
    else:
        await bot.send_message(message.chat.id, 'Нет фильма с таким кодом!')
    await state.clear()

#АДМИН ПАНЕЛЬ
@dp.message(AdminInto.passwd)
async def passwdAdmin(message: Message, state: FSMContext):
    global name
    await state.update_data(passwd = message.text)
    data = message.text
    conn = sqlite3.connect('bot.db')
    cur = conn.cursor()
    cur.execute('SELECT passwd FROM admin WHERE passwd = ? AND name = ?', (data, name))
    if cur.fetchall() != []:
        #ВСТУПЛЕНИЕ В АДМИН ПРАВА
        cur.execute('UPDATE admin SET username_now = ? WHERE name = ? ', (message.from_user.username, name))
        conn.commit()
        cur.execute('SELECT * FROM admin WHERE name = ?', (name, ))
        await bot.send_message(message.chat.id, f'Вы успешно вошли в систему как {name}', reply_markup=Keyboards.AdminKeyboard)
    else:
        await bot.send_message(message.chat.id, 'Неверный пароль')
    await state.clear()

@dp.message(AddFilm.film)
async def addFilmName(message: Message, state: FSMContext):
    if message.text != 'Отмена':
        await state.update_data(film = message.text)
        await bot.send_message(message.chat.id, 'Введи код для фильма')
        await state.set_state(AddFilm.code)
    else:
        await state.clear()
        await bot.send_message(message.chat.id, 'Добавление фильма отменено', reply_markup=Keyboards.AdminKeyboard)

@dp.message(AddFilm.code)
async def addFilmCode(message: Message, state: FSMContext):
    await state.update_data(code = message.text)
    data = await state.get_data()
    film_name = str(data)[10:].split("'")[0]
    film_code = str(data).split("code': '")[1][:-2]
    conn = sqlite3.connect('bot.db')
    cur = conn.cursor()
    cur.execute('INSERT INTO bot (film, code) VALUES (?, ?)', (film_name, film_code))
    conn.commit()
    await bot.send_message(message.chat.id, f'Успешно добавлен фильм \n Название: {film_name} \n Код фильма: {film_code}', reply_markup=Keyboards.AdminKeyboard)
    await state.clear()
    conn.close()

@dp.message(DeleteFilm.code)
async def deleteFilm(message: Message, state: FSMContext):
    if message.text != 'Отмена':
        code_delete = str(message.text)
        conn = sqlite3.connect('bot.db')
        cur = conn.cursor()
        cur.execute('SELECT film FROM bot WHERE code = ?', (code_delete, ))
        if cur.fetchall() != []:
            cur.execute('SELECT film FROM bot WHERE code = ?', (code_delete,))
            await bot.send_message(message.chat.id, f'Фильм {str(cur.fetchall())[3:-4]} успешно удален', reply_markup=Keyboards.AdminKeyboard)
            cur.execute('DELETE FROM bot WHERE code = ?', (code_delete,))
            conn.commit()
        else:
            await bot.send_message(message.chat.id, 'Такого фильма не существует', reply_markup=Keyboards.AdminKeyboard)
        await state.clear()
        conn.close()
    else:
        await state.clear()
        await bot.send_message(message.chat.id, 'Удаление фильма отменено.', reply_markup=Keyboards.AdminKeyboard)

@dp.message(Search.choice)
async def searchChoice(message: Message, state: FSMContext):
    if message.text == 'По названию':
        await bot.send_message(message.chat.id, 'Введите название фильма(можно одним словом из названия)')
        await state.set_state(Search.if_name)
    elif message.text == 'По коду':
        await bot.send_message(message.chat.id, 'Введите код фильма')
        await state.set_state(Search.if_code)
@dp.message(Search.if_name)
async def searchonname(message: Message, state: FSMContext):
    conn = sqlite3.connect('bot.db')
    cur = conn.cursor()
    cur.execute('SELECT film FROM bot')
    if message.text in str(cur.fetchall()) and str(cur.fetchall()) != []:
        cur.execute('SELECT film FROM bot')
        film_name = ''
        film_name_clear2 = ''
        for i in cur.fetchall():
            print(i)
            if message.text.lower() in str(i[0]).lower():
                cur.execute('SELECT code FROM bot WHERE film = ?', (str(i[0]),))
                film_name_clear = str(cur.fetchall()[0])[2:-3]
                film_name = film_name + "\n Полное название:" + i[0] + '\n Код фильма: ' + film_name_clear + '\n-------------------------'


        result = film_name + film_name_clear2

        await bot.send_message(message.chat.id, result, reply_markup=Keyboards.AdminKeyboard)
    else:
        await bot.send_message(message.chat.id, 'Такого фильма не существует', reply_markup=Keyboards.AdminKeyboard)
    await state.clear()
    conn.close()
@dp.message(Search.if_code)
async def searchoncode(message: Message, state: FSMContext):
    conn = sqlite3.connect('bot.db')
    cur = conn.cursor()
    cur.execute('SELECT film FROM bot WHERE code = ?', (message.text, ))
    if cur.fetchall() != []:
        cur.execute('SELECT film FROM bot WHERE code = ?', (message.text,))
        await bot.send_message(message.chat.id, str(cur.fetchall())[3:-4], reply_markup=Keyboards.AdminKeyboard)
    await state.clear()
    conn.close()
#ВСЕ СООБЩЕНИЯ
@dp.message()
async def all_msg(message: Message, state: FSMContext):
    global count_ad
    open('log.txt', 'a', encoding='utf-8').write(message.text + ' @' + message.from_user.username + '\n')
    #ВхОД В АДМИНКУ
    if 'enterAdmin' in message.text:
        conn = sqlite3.connect('bot.db')
        cur = conn.cursor()
        cur.execute('SELECT name FROM admin WHERE name = ?', (message.text[11:], ))
        if cur.fetchall() != []:
            global name
            name = message.text[11:]
            await bot.send_message(message.chat.id, 'Введите пароль учетной записи')
            await state.set_state(AdminInto.passwd)
    #ВЫХОД ИЗ АДМИНКИ
    elif 'exitAdmin' in message.text:
        conn = sqlite3.connect('bot.db')
        cur = conn.cursor()
        cur.execute('SELECT username_now FROM admin WHERE username_now = ?', (message.from_user.username, ))
        cur.execute('UPDATE admin SET username_now = ? WHERE username_now = ?', ('Null', message.from_user.username))
        await bot.send_message(message.chat.id, 'Успешный выход из админки', reply_markup=Keyboards.UserKeyboard)
        conn.commit()
    elif message.text == 'Найти фильм':
        await bot.send_message(message.chat.id, '''Введи код указанный в видео''')
        try:
            ad = open('ads.txt', 'r').read().split('---')[count_ad]
            count_ad += 1
        except:
            ad = open('ads.txt', 'r').read().split('---')[0]
            count_ad = 0
        await bot.send_message(message.chat.id, str(ad), reply_markup=Keyboards.UserKeyboard)
        await state.set_state(FSM_Bot.enter_code)
    elif message.text == 'Добавить фильм':
        conn = sqlite3.connect('bot.db')
        cur = conn.cursor()
        cur.execute('SELECT username_now FROM admin WHERE username_now = ?', (message.from_user.username, ))
        if cur.fetchall() != []:
            await bot.send_message(message.chat.id, 'Введите название фильма', reply_markup=Keyboards.CancelKeyboard)
            await state.set_state(AddFilm.film)
    elif message.text == 'Удалить фильм':
        conn = sqlite3.connect('bot.db')
        cur = conn.cursor()
        cur.execute('SELECT username_now FROM admin WHERE username_now = ?', (message.from_user.username,))
        if cur.fetchall() != []:
            await state.set_state(DeleteFilm.code)
            await bot.send_message(message.chat.id, 'Введи код фильма для удаления', reply_markup=Keyboards.CancelKeyboard)
    elif message.text == 'Найти фильм по названию/коду':
        conn = sqlite3.connect('bot.db')
        cur = conn.cursor()
        cur.execute('SELECT username_now FROM admin WHERE username_now = ?', (message.from_user.username,))
        if cur.fetchall() != []:
            await bot.send_message(message.chat.id, 'По названию или коду?', reply_markup=Keyboards.AdminSearchChoice)
            await state.set_state(Search.choice)
    elif message.text == 'Посмотреть все фильмы':
        conn = sqlite3.connect('bot.db')
        cur = conn.cursor()
        cur.execute('SELECT username_now FROM admin WHERE username_now = ?', (message.from_user.username,))
        if cur.fetchall() != []:
            cur.execute('SELECT film FROM bot')
            all_films = ''
            for i in cur.fetchall():
                all_films = all_films + str(i)[2:-3] + '\n'
            await bot.send_message(message.chat.id, all_films, reply_markup=Keyboards.AdminKeyboard)
    elif message.text == 'Админы':
        conn = sqlite3.connect('bot.db')
        cur = conn.cursor()
        cur.execute('SELECT username_now FROM admin WHERE username_now = ?', (message.from_user.username,))
        if cur.fetchall() != []:
            cur.execute('SELECT name FROM admin')
            await bot.send_message(message.chat.id, str(cur.fetchall()), reply_markup=Keyboards.AdminKeyboard)
    elif message.text == 'Рефералы/реклама':
        conn = sqlite3.connect('bot.db')
        cur = conn.cursor()
        cur.execute('SELECT name FROM admin WHERE username_now = ?', (message.from_user.username,))
        if cur.fetchall() != []:
            await bot.send_message(message.chat.id, "", reply_markup=Keyboards.AdminSearchChoice)
    else:
        conn = sqlite3.connect('bot.db')
        cur = conn.cursor()
        cur.execute('SELECT username_now FROM admin WHERE username_now = ?', (message.from_user.username,))
        if cur.fetchall() == []:
            await bot.send_message(message.chat.id, 'Прости, но я не понимаю. Пожалуйста, выбери что то из предложенных вариантов.', reply_markup=Keyboards.UserKeyboard)
        else:
            await bot.send_message(message.chat.id, "Прости, но я не понимаю. Пожалуйста, выбери что то из предложенных вариантов. Или обратись к администратору", reply_markup=Keyboards.AdminKeyboard)

#ЗАПУСК
if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print('Вышли из программы бота...')