"""L1 only. Caller holds the queue lock. No client, media or credential routines."""
import hashlib
import json

CAPTIONS = 'c82c18d8cafd3f4974945a0584457c06ffae876bc6a9530257bd9107bd64465c'


class PacketError(Exception):
    pass


def load_packet(path, linked):
    if linked(path) or not path.is_file() or path.stat().st_size > 512 * 1024**2:
        raise PacketError('Проверьте файл передачи. Ссылки и нестандартные файлы запрещены.')
    return path.read_bytes()


def resend(base, video_hash, api, hq, directory, linked, dump, close):
    key = hq.identity(video_hash, CAPTIONS, 'study')
    path = directory(base, 'to-hq-v2') / (key + '.json')
    receipt = directory(base, 'l1-receipts') / (key + '.json')
    if linked(path) or linked(receipt):
        raise PacketError('Проверьте папки передачи и квитанций. Ссылки запрещены.')
    try:
        path.lstat()
    except FileNotFoundError:
        # No local payload. Never publish anything on this route.
        head, obj = hq.retry(lambda: hq.existing(api, key))
        if obj is None:
            raise PacketError('Нет пакета на диске и записи в Штабе. Новый разбор не запускался.')
        if hq.validate(obj) != key:
            raise PacketError('Не совпал ключ записи Штаба.')
        digest = hashlib.sha256(hq.encoded(obj)).hexdigest()
        try:
            receipt.lstat()
        except FileNotFoundError:
            note = 'В Штабе уже есть запись. Местной квитанции нет, совпадение с прежним пакетом неизвестно'
        else:
            try:
                proof = json.loads(load_packet(receipt, linked))
                matches = proof['key'] == key and proof['sha256'] == digest
            except (ValueError, TypeError, KeyError, OSError, PacketError):
                matches = False
            if not matches:
                raise PacketError('Квитанция не совпала с записью. Сохраните обе версии для сверки.')
            note = 'Содержание в Штабе повторно сверено с квитанцией'
        return key, head, obj, note, True

    try:
        raw = load_packet(path, linked)
        obj = json.loads(raw)
        if hq.validate(obj) != key or hq.encoded(obj) != raw:
            raise ValueError()
    except Exception as exc:
        raise PacketError('Не удалось проверить пакет. Не удаляйте файл. Сохраните копию и передайте на локальную проверку.') from exc

    head = hq.retry(lambda: hq.publish(api, obj))
    note = 'Передан прежний пакет. Новая подборка не проверялась'
    proof = dict(key=key, head=head, sha256=hashlib.sha256(raw).hexdigest())
    # A local failure cannot revoke the remote read-back. Keep the packet
    # until the receipt and journal are both durable and the file still matches.
    try:
        dump(receipt, proof)
        if json.loads(load_packet(receipt, linked)) != proof:
            raise ValueError()
        close(key)
        if load_packet(path, linked) != raw:
            raise ValueError()
        path.unlink()
    except Exception:
        note += ' · Местная запись или очистка не завершена. Проверьте диск и повторите «Дослать»'
    return key, head, obj, note, False
