import sys, sqlite3, zlib, requests
from discord.ext import commands
from datetime import datetime

from cogs.error import GlobalErrorHandler

# Convert rows to dictonaries
def row_factory(cursor, row):
    rows = {}
    for i, col in enumerate(cursor.description):
        rows[col[0]] = row[i]

    return rows

try:
    # Initialize database
    db = sqlite3.connect("db/spade-squad.db")
    db.row_factory = row_factory
    with open("db/schema.sql","r") as schema:
        db.executescript(schema.read())
except Exception as err:
    print(f"Failed initializing database: {err}")
    sys.exit()


# Archive cog
class Archive(commands.Cog):
    def __init__(self, client):
        self.client = client

    # Add channel
    @commands.command()
    @commands.max_concurrency(1)
    async def add_channel(self, ctx, channel_id):
        try:
            # Get channel
            channel = self.client.get_channel(int(channel_id))
            if not channel:
                raise commands.ChannelNotFound(channel_id)
            elif str(channel.type) != "text":
                raise commands.ChannelNotReadable(channel_id)
        except ValueError:
            raise commands.BadArgument("must be a channel ID")

        # Add category if not in the database
        if channel.category:
            category_exists = db.execute(
                "SELECT 1 FROM categories WHERE ctg_id == ?",
                (channel.category.id,)).fetchone()

            if not category_exists:
                insert_category(channel.category)
                db.commit()

        # Add channel if not in the database
        channel_exists = db.execute(
            "SELECT 1 FROM channels WHERE chn_id == ?",
            (channel.id,)).fetchone()

        if not channel_exists:
            insert_channel(channel)
            db.commit()
            await ctx.message.reply(f"""
                Channel `{channel.name}` saved successfully""",
                mention_author=False)
        else:
            await ctx.message.reply(f"""
                This channel is already in the database""",
                mention_author=False)


    # Update
    @commands.command()
    @commands.max_concurrency(1)
    async def update(self, ctx):
        cur, counter = db.cursor(), []
        channels = cur.execute("SELECT chn_id, name FROM channels").fetchall()

        if len(channels) < 1:
            await ctx.message.reply(
                "There are no channels to update",
                mention_author=False)
            return

        for i, db_channel in enumerate(channels):
            try:
                channel = self.client.get_channel(db_channel["chn_id"])
                if not channel:
                    raise commands.ChannelNotFound(db_channel["chn_id"])
                elif str(channel.type) != "text":
                    raise commands.ChannelNotReadable(db_channel["chn_id"])
            except ValueError:
                raise commands.BadArgument("must be a channel ID")

            counter.append({"users":0, "messages":0})

            # Loop through channel messages
            async for msg in channel.history(limit=None, oldest_first=False):
                # Add user if not in the database
                user_exists = cur.execute(
                    "SELECT 1 FROM users WHERE usr_id == ?",
                    (msg.author.id,)).fetchone()

                if not user_exists:
                    await insert_user(msg.author)
                    counter[i]["users"] += 1

                # Break out if saved message found
                if cur.execute("SELECT 1 FROM messages WHERE msg_id == ?",
                    (msg.id,)).fetchone(): break

                # Add message
                insert_message(msg)

                # Add attachment data
                for file in msg.attachments:
                    filename_count = cur.execute("""
                        SELECT COUNT(1) FROM attachments WHERE original_filename == ?""",
                        (file.filename,)).fetchone()["COUNT(1)"]

                    filename = file.filename

                    if filename_count > 0:
                        try: ext = filename[filename.rindex("."):len(filename)]
                        except: ext = ""
                        filename = f"{filename[:len(filename) - len(ext)]}({filename_count}){ext}"

                    print(filename)

                    db.execute("""INSERT INTO attachments VALUES (?,?,?,?,?,?,?,?);""", (
                        file.id, file.url, msg.id, file.size,
                        filename, file.filename, 0, None))

                    db.commit()

                counter[i]["messages"] += 1
                db.commit()
            # Commit new messages

            print(f"Finished updating channel {db_channel['name']}\n")

        # Format summary
        reply = (
            f"```asciidoc\n===== Finished updating {len(channels)} "+
            f"channel{'' if len(channels) == 1 else 's'} =====\n``````css\n")

        for i in range(len(channels)):
            msgs = counter[i]["messages"]
            reply +=f"    #{channels[i]['chn_id']} [{msgs} new message{'' if msgs == 1 else 's'}]\n"

        print(reply+"```")
        await ctx.message.reply(reply+"```", mention_author=False)


    @commands.command()
    async def download(self, ctx):
        cur = db.cursor()
        attachments = cur.execute("""
            SELECT atc_id, url, size, filename,
            original_filename, checksum FROM attachments
            ORDER BY message DESC""").fetchall()

        print(len(attachments))

        # Loop through attachments
        for attachment in attachments:
            # Skip if file is writen or file has no content
            if attachment["checksum"] != 0 or attachment["size"] == 0:
                print("file exists")
                continue

            # Download file content
            file_content = requests.get(attachment["url"]).content

            # Get CRC32 checksum of the file
            checksum = zlib.crc32(file_content)
            original_file = cur.execute("""
                SELECT atc_id, filename, content FROM attachments
                WHERE checksum == ?""",
                (checksum,)).fetchone()

            if original_file:
                # Make sure this was not a collision
                if original_file["content"] == file_content:
                    # Change filename to first instance
                    print(f"{original_file['filename']} content exists, skipping ...")
                    cur.execute("UPDATE attachments SET filename = ? WHERE atc_id == ?",
                        (original_file["filename"], attachment["atc_id"]))
                else:
                    print("collision happened")
                    content_exists = False

            if not original_file:
                # Save file and checksum
                cur.execute("UPDATE attachments SET checksum = ?, content = ? WHERE atc_id == ?",
                    (checksum, file_content, attachment["atc_id"]))

                print(f"Saved {attachment['filename']}")

            db.commit()

        await ctx.message.reply("Finished downloading all attachments", mention_author=False)


# Annoying stuff
def insert_category(category):
    db.execute("""
    INSERT INTO categories VALUES (?,?,?,?,?,?);""", (
        category.id, category.name,
        datetime.timestamp(category.created_at),
        category.mention, category.position,
        str(category.type)))

def insert_channel(channel):
    db.execute("""
    INSERT INTO channels VALUES (?,?,?,?,?,?,?,?,?);""", (
        channel.id, channel.name, channel.topic,
        datetime.timestamp(channel.created_at),
        channel.mention, channel.position,
        channel.category.id if channel.category else None,
        channel.slowmode_delay, str(channel.category.type)))

async def insert_user(user):
    db.execute("""
    INSERT INTO users VALUES (?,?,?,?,?,?,?,?,?,?,?);""", (
        user.id, user.name, user.display_name,
        user.discriminator, user.mention,
        datetime.timestamp(user.created_at), str(user.avatar_url),
        user.avatar, user.bot, user.system, user.colour.value))

    url = str(user.avatar_url)
    filename = url[url.rindex("/")+1: len(url)].split("?")[0]
    with open(f"db/avatars/{filename}", "wb") as avatar:
        avatar.write(await user.avatar_url.read())

    print(f"Added {user.name}")

def insert_message(msg):
    db.execute("""
    INSERT INTO messages VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?);""", (
        msg.id, str(msg.type), msg.author.id, msg.channel.id, msg.webhook_id,
        msg.jump_url, msg.reference.message_id if msg.reference else None,
        datetime.timestamp(msg.created_at),
        datetime.timestamp(msg.edited_at) if msg.edited_at else None,
        msg.content, msg.clean_content, msg.system_content, msg.pinned,
        msg.mention_everyone, 1 if len(msg.attachments) > 0 else 0))


async def setup(client):
    await client.add_cog(Archive(client))
