"""Телефон как камера: поиск в домашней сети, связь по коду и картинка от Clapcast Camera (папка android)."""
import hashlib
import hmac
import json
import os
import secrets
import select
import socket
import ssl
import struct
import time

import cv2
import numpy as np
from PySide6.QtNetwork import QAbstractSocket, QNetworkInterface

import store
from lang import tr

PORT = 47811
QUESTION = b"CLAPCAST1?"
FILE = "phone.json"
SILENT_SEC = 1.0        # столько ждём кадр за один read()

# --- связь по коду (SPAKE2): сам код по сети не передаётся. Те же шаги в android/.../Pairing.java ---
P = int("FFFFFFFFFFFFFFFFC90FDAA22168C234C4C6628B80DC1CD129024E088A67CC74020BBEA63B139B22514A0879"
        "8E3404DDEF9519B3CD3A431B302B0A6DF25F14374FE1356D6D51C245E485B576625E7EC6F44C42E9A637ED6B"
        "0BFF5CB6F406B7EDEE386BFB5A899FA5AE9F24117C4B1FE649286651ECE45B3DC2007CB8A163BF0598DA4836"
        "1C55D39A69163FA8FD24CF5F83655D23DCA3AD961C62F356208552BB9ED529077096966D670C354E4ABC9804"
        "F1746C08CA18217C32905E462E36CE3BE39E772C180E86039B2783A2EC07A28FB5C55DF06F4C52C9DE2BCBF6"
        "955817183995497CEA956AE515D2261898FA051015728E5A8AACAA68FFFFFFFFFFFFFFFF", 16)
G = 2


def _sha(data):
    return hashlib.sha256(data).digest()


def _point(name):
    return pow(int.from_bytes(b"".join(_sha(f"{name}{i}".encode()) for i in range(9)), "big"), 2, P)


M, N = _point("clapcast computer"), _point("clapcast phone")


class Pairing:
    """Сторона компьютера. certificate: SHA-256 сертификата телефона, с которым говорим."""

    def __init__(self, code, certificate):
        self.certificate = certificate
        self.w = int.from_bytes(_sha(f"clapcast code {code}".encode()), "big")
        self.x = secrets.randbits(512)
        self.mine = pow(G, self.x, P) * pow(M, self.w, P) % P

    def meet(self, theirs):
        if not 1 < theirs < P - 1:
            raise PhoneError(tr("Телефон ответил непонятно. Обновите приложение на нём."))
        shared = pow(theirs * pow(N, -self.w, P) % P, self.x, P)
        self.key = _sha(self.certificate + b"".join(
            n.to_bytes(256, "big") for n in (self.mine, theirs, shared, self.w)))

    def proof(self, side):
        return hmac.new(self.key, side.encode(), hashlib.sha256).hexdigest()


class PhoneError(Exception):
    """Текст для пользователя."""


# --- сохранённый телефон ---
def load():
    """{"id", "name", "address", "port", "pin", "token"} или None."""
    try:
        return json.loads((store.DATA_DIR / FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def save(phone):
    store.DATA_DIR.mkdir(parents=True, exist_ok=True)
    fresh = store.DATA_DIR / (FILE + ".tmp")
    fresh.write_text(json.dumps(phone, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(fresh, store.DATA_DIR / FILE)


def with_phone(names):
    """Список камер, в конце которого стоит связанный телефон."""
    phone = load()
    return names + [phone["name"]] if phone and phone["name"] not in names else names


# --- поиск ---
def _targets():
    """Куда спрашивать: вся сеть разом и каждый адрес отдельно, ведь роутеры часто глушат общие запросы."""
    found = {"255.255.255.255"}
    for card in QNetworkInterface.allInterfaces():
        flags = card.flags()
        if not flags & QNetworkInterface.IsUp or flags & (QNetworkInterface.IsLoopBack
                                                          | QNetworkInterface.IsPointToPoint):
            continue
        for entry in card.addressEntries():
            if entry.ip().protocol() != QAbstractSocket.IPv4Protocol or entry.ip().isLinkLocal():
                continue
            mine = entry.ip().toString()
            found.add(entry.broadcast().toString())
            home = mine.rsplit(".", 1)[0]
            found.update(f"{home}.{i}" for i in range(1, 255))
            found.discard(mine)
    return sorted(found - {""})


def discover(seconds=1.5, wanted=None, targets=None):
    """Телефоны с открытым Clapcast Camera. wanted: id, с которым можно закончить раньше."""
    phones = {}
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.setblocking(False)
        for target in targets or _targets():
            try:
                s.sendto(QUESTION, target if isinstance(target, tuple) else (target, PORT))
            except OSError:
                pass            # этой сети сейчас нет
        until = time.monotonic() + seconds
        while (left := until - time.monotonic()) > 0:
            if not select.select([s], [], [], left)[0]:
                break
            try:
                data, (address, _) = s.recvfrom(1024)
                answer = json.loads(data)
                if answer.get("clapcast") != 1:
                    continue
                phones[str(answer["id"])] = {
                    "id": str(answer["id"]), "name": str(answer["name"])[:60], "address": address,
                    "port": int(answer["port"]), "pairing": bool(answer.get("pairing"))}
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                continue        # чужой ответ или адрес, где никого нет
            if wanted in phones:
                break
    return list(phones.values())


# --- разговор ---
class _Talk:
    """Защищённое соединение: байт вида, 4 байта длины, данные."""
    BIGGEST = 4_000_000

    def __init__(self, address, port, timeout=2.0):
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE         # подпись телефона проверяем сами: по pin или коду
        raw = socket.create_connection((address, port), timeout)
        try:
            raw.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            raw.settimeout(5)
            self.socket = context.wrap_socket(raw)
        except BaseException:
            raw.close()
            raise
        self.pin = _sha(self.socket.getpeercert(True))
        self.buffer = bytearray()

    def send(self, kind, data=b""):
        self.socket.sendall(kind + struct.pack(">I", len(data)) + data)

    def say(self, **message):
        self.send(b"J", json.dumps(message).encode())

    def next(self):
        """(вид, данные). TimeoutError, если пока пусто: начатое сообщение не теряется."""
        while True:
            if len(self.buffer) >= 5:
                size = struct.unpack(">I", self.buffer[1:5])[0]
                if size > self.BIGGEST:
                    raise ConnectionError("too big")
                if len(self.buffer) >= 5 + size:
                    kind, data = bytes(self.buffer[:1]), bytes(self.buffer[5:5 + size])
                    del self.buffer[:5 + size]
                    return kind, data
            piece = self.socket.recv(65536)
            if not piece:
                raise ConnectionError("closed")
            self.buffer += piece

    def answer(self):
        kind, data = self.next()
        message = json.loads(data) if kind == b"J" else None
        if not isinstance(message, dict):
            raise ConnectionError("unexpected message")
        return message

    def close(self):
        self.socket.close()


def pair(address, code, port=PORT):
    """Связывает с телефоном по коду с его экрана и запоминает его."""
    try:
        talk = _Talk(address, port)
    except OSError:
        raise PhoneError(tr("Телефон не отвечает. Проверьте, что на нём открыт Clapcast Camera и сеть "
                            "Wi-Fi та же.")) from None
    try:
        pairing = Pairing(code, talk.pin)
        talk.say(pair=f"{pairing.mine:x}", name=socket.gethostname())
        answer = talk.answer()
        if answer.get("error") == "closed":
            raise PhoneError(tr("Телефон сейчас не показывает код. Нажмите на нём «Другой компьютер»."))
        pairing.meet(int(answer.get("pair", "0"), 16))
        talk.say(proof=pairing.proof("computer"))
        answer = talk.answer()
        # второе условие: код знает и телефон, а не кто-то посередине
        if "error" in answer or not hmac.compare_digest(str(answer.get("proof")), pairing.proof("phone")):
            raise PhoneError(tr("Код не подошёл. Посмотрите на телефон и введите ещё раз."))
        phone = {"id": talk.pin.hex()[:16], "name": str(answer["name"])[:60], "address": address,
                 "port": port, "pin": talk.pin.hex(), "token": str(answer["token"])}
    except (OSError, ValueError, KeyError):
        raise PhoneError(tr("Связь с телефоном прервалась. Попробуйте ещё раз.")) from None
    finally:
        talk.close()
    save(phone)
    return phone


class Capture:
    """Камера телефона с методами cv2.VideoCapture. Она включена, пока открыто соединение."""

    def __init__(self, phone):
        self.talk = None
        self.error = ""
        if self._connect(phone):
            return
        moved = [p for p in discover(wanted=phone["id"]) if p["id"] == phone["id"]]
        if moved and self._connect({**phone, "address": moved[0]["address"], "port": moved[0]["port"]}):
            save({**phone, "address": moved[0]["address"], "port": moved[0]["port"]})

    def _connect(self, phone):
        try:
            talk = _Talk(phone["address"], phone["port"], timeout=1.2)
        except OSError:
            return False
        try:
            if talk.pin.hex() == phone["pin"]:          # ключ показываем только своему телефону
                talk.say(token=phone["token"])
                answer = talk.answer()
                if "error" not in answer:
                    talk.socket.settimeout(SILENT_SEC)
                    self.talk = talk
                    return True
                self.error = answer["error"]
        except (OSError, ValueError):
            pass
        talk.close()
        return False

    def isOpened(self):
        return self.talk is not None

    def set(self, *_):
        return False

    def read(self):
        try:
            if self.talk is None:
                return False, None
            kind, data = self.talk.next()
            if kind != b"F":
                self.error = "camera"
                return False, None
            self.talk.send(b"A")
        except TimeoutError:
            return False, None
        except (OSError, AttributeError):       # связь пропала или камеру уже закрыли
            self.release()
            return False, None
        image = cv2.imdecode(np.frombuffer(data, np.uint8, offset=1), cv2.IMREAD_COLOR)
        if image is None:
            return False, None
        turn = data[0] % 4
        return True, image if not turn else cv2.rotate(image, turn - 1)     # 0: 90°, 1: 180°, 2: 270°

    def release(self):
        talk, self.talk = self.talk, None
        if talk:
            talk.close()
