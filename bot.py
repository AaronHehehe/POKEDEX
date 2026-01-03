import discord
from discord.ext import commands
import sqlite3
import random
import datetime
MAX_POKEMON = 18
MAX_LEVEL = 120 
 
intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

def get_first_user_pokemon(user_id):
    conn = sqlite3.connect("pokemon.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT pokemon_name, level,
               bonus_hp, bonus_atk, bonus_def, bonus_speed
        FROM user_pokemon
        WHERE user_id=?
        ORDER BY id
        LIMIT 1
    """, (str(user_id),))

    result = cursor.fetchone()
    conn.close()
    return result

def create_ai_pokemon():
    name = get_random_pokemon()
    level = random.randint(5, 50)

    bonus = level // 10
    stats = get_pokemon_stats(
        name,
        (bonus, bonus, bonus, bonus)
    )

    return {
        "name": name,
        "level": level,
        "hp": stats["hp"],
        "atk": stats["atk"],
        "def": stats["def"],
        "speed": stats["speed"]
    }

def get_pokemon(name):
    conn = sqlite3.connect("pokemon.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT Name, Type1, Type2, HP, Attack, Defense, SpAtk, SpDef, Speed "
        "FROM Pokemon WHERE LOWER(Name)=?",
        (name.lower(),)
    )

    result = cursor.fetchone()
    conn.close()
    return result

def count_user_pokemon(user_id):
    conn = sqlite3.connect("pokemon.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT COUNT(*)
        FROM user_pokemon
        WHERE user_id=?
    """, (str(user_id),))

    count = cursor.fetchone()[0]
    conn.close()
    return count


def get_random_pokemon():
    conn = sqlite3.connect("pokemon.db")
    cursor = conn.cursor()

    cursor.execute("SELECT Name FROM Pokemon ORDER BY RANDOM() LIMIT 1")
    result = cursor.fetchone()

    conn.close()
    return result[0]

def get_bonus_from_level(level):
    return level // 10

def get_pokemon_stats(name, bonus):
    conn = sqlite3.connect("pokemon.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT HP, Attack, Defense, Speed
        FROM Pokemon
        WHERE LOWER(Name)=?
    """, (name.lower(),))

    base = cursor.fetchone()
    conn.close()

    if not base:
        return None

    hp = int(base[0])
    atk = int(base[1])
    deff = int(base[2])
    speed = int(base[3])

    bonus_hp, bonus_atk, bonus_def, bonus_speed = bonus

    return {
        "hp": hp + bonus_hp,
        "atk": atk + bonus_atk,
        "def": deff + bonus_def,
        "speed": speed + bonus_speed
    }

@bot.event
async def on_ready():
    print(f"Bot login sebagai {bot.user}")

@bot.command()
async def battle(ctx):
    player = get_first_user_pokemon(ctx.author.id)

    if not player:
        await ctx.send("❌ Kamu tidak punya Pokémon untuk bertarung.")
        return

    name, level, bhp, batk, bdef, bspd = player
    p_stats = get_pokemon_stats(name, (bhp, batk, bdef, bspd))

    player_pokemon = {
        "name": name,
        "level": level,
        "hp": p_stats["hp"],
        "atk": p_stats["atk"],
        "def": p_stats["def"],
        "speed": p_stats["speed"]
    }

    ai = create_ai_pokemon()

    log = []
    log.append(
        f"⚔️ **BATTLE DIMULAI**\n"
        f"👤 {player_pokemon['name']} (Lv.{player_pokemon['level']})\n"
        f"🧠 {ai['name']} (Lv.{ai['level']})\n"
    )

    # tentukan giliran
    turn_player = player_pokemon["speed"] >= ai["speed"]

    while player_pokemon["hp"] > 0 and ai["hp"] > 0:
        if turn_player:
            dmg = max(1, player_pokemon["atk"] - ai["def"] // 2)
            ai["hp"] -= dmg
            log.append(
                f"👤 {player_pokemon['name']} menyerang! (-{dmg} HP)"
            )
        else:
            dmg = max(1, ai["atk"] - player_pokemon["def"] // 2)
            player_pokemon["hp"] -= dmg
            log.append(
                f"🧠 {ai['name']} menyerang! (-{dmg} HP)"
            )

        turn_player = not turn_player

        if len(log) >= 10:
            break  # biar tidak kepanjangan

    if player_pokemon["hp"] > 0:
        log.append("🏆 **KAMU MENANG!**")
    else:
        log.append("💀 **KAMU KALAH...**")

    await ctx.send("\n".join(log))

@bot.command()
async def pokedex(ctx, *, name):
    pokemon = get_pokemon(name)

    if not pokemon:
        await ctx.send("❌ Pokémon tidak ditemukan!")
        return

    name, type1, type2, hp, atk, defn, spatk, spdef, speed = pokemon

    embed = discord.Embed(
        title=name,
        color=0xE3350D
    )
    embed.add_field(name="Type", value=f"{type1} / {type2 or '-'}", inline=False)
    embed.add_field(name="HP", value=hp)
    embed.add_field(name="Attack", value=atk)
    embed.add_field(name="Defense", value=defn)
    embed.add_field(name="Sp. Attack", value=spatk)
    embed.add_field(name="Sp. Defense", value=spdef)
    embed.add_field(name="Speed", value=speed)

    await ctx.send(embed=embed)


@bot.command()
async def catch(ctx):
    # 🔒 cek limit
    total = count_user_pokemon(ctx.author.id)
    if total >= MAX_POKEMON:
        await ctx.send(
            f"🎒 Pokémon kamu sudah penuh!\n"
            f"📦 Maksimal: {MAX_POKEMON}\n"
            f"🗑️ Gunakan `!release` untuk membuang Pokémon."
        )
        return

    name = get_random_pokemon()

    if random.randint(1, 100) > 70:
        await ctx.send("❌ Pokémon kabur!")
        return

    level = random.randint(1, 50)
    bonus = level // 10
    bonus_hp = bonus_atk = bonus_def = bonus_speed = bonus

    conn = sqlite3.connect("pokemon.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO user_pokemon (
            user_id, pokemon_name, level,
            bonus_hp, bonus_atk, bonus_def, bonus_speed,
            caught_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        str(ctx.author.id),
        name,
        level,
        bonus_hp,
        bonus_atk,
        bonus_def,
        bonus_speed,
        datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))
    conn.commit()
    conn.close()

    stats = get_pokemon_stats(
        name,
        (bonus_hp, bonus_atk, bonus_def, bonus_speed)
    )

    await ctx.send(
        f"🎉 **Kamu menangkap {name}!**\n"
        f"⭐ Level: {level}\n\n"
        f"❤️ HP: {stats['hp']}\n"
        f"⚔️ ATK: {stats['atk']}\n"
        f"🛡️ DEF: {stats['def']}\n"
        f"⚡ SPEED: {stats['speed']}\n\n"
        f"📦 Slot: {total + 1}/{MAX_POKEMON}"
    )

@bot.command()
async def mypokemon(ctx):
    conn = sqlite3.connect("pokemon.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT pokemon_name, level,
               bonus_hp, bonus_atk, bonus_def, bonus_speed
        FROM user_pokemon
        WHERE user_id=?
        ORDER BY id
    """, (str(ctx.author.id),))

    rows = cursor.fetchall()
    conn.close()

    if not rows:
        await ctx.send("📭 Kamu belum punya Pokémon.")
        return

    embed = discord.Embed(
        title=f"🎒 Pokémon {ctx.author.name}",
        color=0x3B4CCA
    )

    for i, (name, level, bhp, batk, bdef, bspd) in enumerate(rows, start=1):
        stats = get_pokemon_stats(name, (bhp, batk, bdef, bspd))

        embed.add_field(
            name=f"{i}. {name} (Lv.{level}/{MAX_LEVEL})",
            value=(
                f"❤️ HP: {stats['hp']}\n"
                f"⚔️ ATK: {stats['atk']}\n"
                f"🛡️ DEF: {stats['def']}\n"
                f"⚡ SPEED: {stats['speed']}"
            ),
            inline=False
        )
        
    total = len(rows)
    embed.description = f"📦 Slot Pokémon: {total}/{MAX_POKEMON}"

    await ctx.send(embed=embed)


@bot.command()
async def release(ctx, index: int):
    conn = sqlite3.connect("pokemon.db")
    cursor = conn.cursor()

    # Ambil Pokémon berdasarkan urutan
    cursor.execute("""
        SELECT id, pokemon_name, level
        FROM user_pokemon
        WHERE user_id=?
        ORDER BY id
    """, (str(ctx.author.id),))

    rows = cursor.fetchall()

    if not rows:
        await ctx.send("📭 Kamu tidak punya Pokémon.")
        conn.close()
        return

    if index < 1 or index > len(rows):
        await ctx.send("❌ Nomor Pokémon tidak valid.")
        conn.close()
        return

    pokemon_id, name, level = rows[index - 1]

    cursor.execute(
        "DELETE FROM user_pokemon WHERE id=?",
        (pokemon_id,)
    )

    conn.commit()
    conn.close()

    await ctx.send(
        f"🗑️ **{name} (Lv.{level})** berhasil dibuang."
    )

@bot.command()
async def feed(ctx, index: int):
    conn = sqlite3.connect("pokemon.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, pokemon_name, level,
               bonus_hp, bonus_atk, bonus_def,
               bonus_spatk, bonus_spdef, bonus_speed
        FROM user_pokemon
        WHERE user_id=?
        ORDER BY id
    """, (str(ctx.author.id),))

    rows = cursor.fetchall()

    if not rows:
        await ctx.send("📭 Kamu tidak punya Pokémon.")
        conn.close()
        return

    if index < 1 or index > len(rows):
        await ctx.send("❌ Nomor Pokémon tidak valid.")
        conn.close()
        return

    (pid, name, level,
     bhp, batk, bdef, bsa, bsd, bspd) = rows[index - 1]

    if level >= MAX_LEVEL:
        await ctx.send(f"🧢 **{name}** sudah level maksimal ({MAX_LEVEL}).")
        conn.close()
        return

    new_level = level + 1

    # cek bonus lama & baru
    old_bonus = level // 10
    new_bonus = new_level // 10
    gained = new_bonus - old_bonus

    if gained > 0:
        bhp += gained
        batk += gained
        bdef += gained
        bsa += gained
        bsd += gained
        bspd += gained

    cursor.execute("""
        UPDATE user_pokemon
        SET level=?, bonus_hp=?, bonus_atk=?, bonus_def=?,
            bonus_spatk=?, bonus_spdef=?, bonus_speed=?
        WHERE id=?
    """, (new_level, bhp, batk, bdef, bsa, bsd, bspd, pid))

    conn.commit()
    conn.close()

    msg = f"🍖 **{name}** naik level!\n⬆️ {level} → {new_level}"

    if gained > 0:
        msg += "\n✨ **BONUS STAT +1 KE SEMUA!**"

    await ctx.send(msg)


bot.run("")
