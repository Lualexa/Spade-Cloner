from typing import TypeAlias


from datetime import datetime
from tkinter import N
from ijson.common import integer_or_decimal
from pydantic import BaseModel

class EmbedMedia(BaseModel):
    url: str
    width: int
    height: int

class EmbedAuthor(BaseModel):
    name: str
    url: str

class EmbedField(BaseModel):
    name: str
    value: str
    isInline: bool

class Attachment(BaseModel):
    id: int
    url: str
    fileName: str
    fileSizeBytes: int

class Sticker(BaseModel):
    id: int
    name: str
    format: str
    sourceUrl: str

class Emoji(BaseModel):
    id: int
    name: str
    code: str
    isAnimated: bool
    imageUrl: str

class Role(BaseModel):
    id: int
    name: str
    color: str
    position: int

class User(BaseModel):
    id: int
    name: str
    discriminator: str | int | None = None
    nickname: str
    avatarUrl: str
    color: str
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
    thumbnail: EmbedMedia | None = None
    video: list[EmbedMedia] | None = None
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
