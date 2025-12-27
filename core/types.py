from pydantic import BaseModel
from blacklist.terms import blacklisted, blacklisted_usernames
from core.constants import MAX_FILE_SIZE

class EmbedMedia(BaseModel):
    url: str
    width: int
    height: int

class EmbedAuthor(BaseModel):
    name: str
    url: str | None = None
    iconUrl: str | None = None

class EmbedFooter(BaseModel):
    text: str
    iconUrl: str | None = None

class EmbedField(BaseModel):
    name: str
    value: str
    isInline: bool

class Attachment(BaseModel):
    id: str
    url: str
    fileName: str
    fileSizeBytes: int

    def is_too_big(self) -> bool:
        return self.fileSizeBytes > MAX_FILE_SIZE

class Sticker(BaseModel):
    id: str
    name: str
    format: str
    sourceUrl: str

class Emoji(BaseModel):
    id: str
    name: str
    code: str
    isAnimated: bool
    imageUrl: str

class Role(BaseModel):
    id: int
    name: str
    color: str | None = None
    position: int

class User(BaseModel):
    id: int
    name: str
    discriminator: str | int | None = None
    nickname: str
    avatarUrl: str
    color: str | None = None
    isBot: bool
    roles: list[Role] | None = None

class Reaction(BaseModel):
    emoji: Emoji
    count: int
    users: list[User]

class Embed(BaseModel):
    title: str
    description: str
    url: str | None = None
    timestamp: str | None = None
    color: str | None = None
    author: EmbedAuthor | None = None
    footer: EmbedFooter | None = None
    thumbnail: EmbedMedia | None = None
    video: EmbedMedia | None = None
    images: list[EmbedMedia] | None = None
    fields: list[EmbedField] | None = None
    inlineEmojis: list[Emoji] | None = None

class Message(BaseModel):
    id: int
    type: str
    timestamp: str
    timestampEdited: str | None = None
    callEndedTimestamp: str | None = None
    isPinned: bool
    content: str
    author: User
    attachments: list[Attachment]
    embeds: list[Embed]
    stickers: list[Sticker]
    reactions: list[Reaction]
    mentions: list[User]
    inlineEmojis: list[Emoji]


    def is_blacklisted(self) -> bool:
        username = self.author.name
        msg = self.content.lower()
        for name in blacklisted_usernames:
            if name in username:
                return True

        if not msg or len(msg) < 4:
            return False

        for word in blacklisted:
            word = word.lower()
            try:
                index: int = msg.index(word.strip())

                # Word if strict so we instantly return true
                if word == word.strip():
                    return True

                if index + len(word) == len(msg) and word[-1] == " ":
                    word = word[:-1]

                if index == 0 and word[0] == " ":
                    word = word[1:]
                
                if index + len(word) == len(msg):
                    return msg[index-1] == " "

                if word in msg:
                    return True

            except ValueError:
                continue # Not indexed in message

        return False
