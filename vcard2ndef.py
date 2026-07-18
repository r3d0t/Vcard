#!/usr/bin/env python3
"""
vcard2ndef.py  -  Turn contact details into an NDEF vCard record and the
Proxmark3 'hf mfu wrbl' commands to write it onto an NTAG21x tag.

Just run it and answer the prompts. Blank = skip an optional field.
"""

# ---- tag presets: usable user-memory bytes per chip -------------------------
TAG_CAPACITY = {
    "NTAG213": 144,
    "NTAG215": 504,
    "NTAG216": 888,
}
START_PAGE = 4          # user memory begins at page 4 on NTAG/Ultralight
PAGE_SIZE  = 4          # bytes per page


def build_vcard(fields):
    """Assemble a vCard 3.0 text block from a dict of fields (CRLF endings)."""
    lines = ["BEGIN:VCARD", "VERSION:3.0"]

    first, last = fields.get("first", ""), fields.get("last", "")
    if first or last:
        lines.append(f"N:{last};{first}")                 # structured: Family;Given
        lines.append(f"FN:{(first + ' ' + last).strip()}")  # display name
    if fields.get("org"):
        lines.append(f"ORG:{fields['org']}")
    if fields.get("title"):
        lines.append(f"TITLE:{fields['title']}")
    if fields.get("phone"):
        lines.append(f"TEL;TYPE=CELL:{fields['phone']}")
    if fields.get("email"):
        lines.append(f"EMAIL:{fields['email']}")
    if fields.get("url"):
        lines.append(f"URL:{fields['url']}")
    if fields.get("note"):
        lines.append(f"NOTE:{fields['note']}")

    lines.append("END:VCARD")
    return "\r\n".join(lines) + "\r\n"


def build_ndef(vcard_text):
    """Wrap the vCard text in an NDEF MIME record + Type-2 tag TLV, padded."""
    payload = vcard_text.encode("utf-8")
    mime = b"text/vcard"

    short = len(payload) < 256
    flags = 0x80 | 0x40 | 0x02          # MB | ME | TNF=MIME(010)
    if short:
        flags |= 0x10                   # SR (short record)
        header = bytes([flags, len(mime), len(payload)])
    else:
        header = bytes([flags, len(mime)]) + len(payload).to_bytes(4, "big")

    record = header + mime + payload

    if len(record) < 255:               # single-byte TLV length
        tlv = bytes([0x03, len(record)]) + record
    else:                               # 3-byte TLV length: 03 FF hi lo
        tlv = bytes([0x03, 0xFF]) + len(record).to_bytes(2, "big") + record
    tlv += b"\xFE"                       # terminator

    while len(tlv) % PAGE_SIZE:          # pad to whole pages
        tlv += b"\x00"
    return tlv


def rule(width=60):
    return "-" * width


def main():
    print(rule())
    print("  vCard  ->  NDEF  ->  Proxmark3 wrbl")
    print(rule())
    print("  Press Enter to skip any optional field.\n")

    fields = {
        "first": input("  First name    : ").strip(),
        "last":  input("  Last name     : ").strip(),
        "phone": input("  Phone number  : ").strip(),
        "url":   input("  URL           : ").strip(),
        "email": input("  Email (opt)   : ").strip(),
        "org":   input("  Organization  : ").strip(),
        "title": input("  Job title     : ").strip(),
        "note":  input("  Note (opt)    : ").strip(),
    }

    chip = (input(f"\n  Chip [NTAG213/215/216, default 213]: ").strip() or "NTAG213").upper()
    if not chip.startswith("NTAG"):
        chip = "NTAG" + chip
    capacity = TAG_CAPACITY.get(chip, 144)

    vcard = build_vcard(fields)
    tlv = build_ndef(vcard)
    hexstr = tlv.hex().upper()
    pages = len(tlv) // PAGE_SIZE
    fits = len(tlv) <= capacity
    last_user_page = START_PAGE + capacity // PAGE_SIZE - 1   # e.g. 39 on NTAG213

    # ---- summary ----
    print("\n" + rule())
    print("  vCard text")
    print(rule())
    print(vcard.replace("\r\n", "\n"), end="")

    print(rule())
    print("  Summary")
    print(rule())
    print(f"  vCard bytes : {len(vcard.encode())}")
    print(f"  On-tag bytes: {len(tlv)}  ({pages} pages, {START_PAGE}..{START_PAGE+pages-1})")
    print(f"  {chip} limit : {capacity} bytes  ->  {'FITS' if fits else 'TOO BIG'}")

    # ---- full stream ----
    print("\n" + rule())
    print("  Full stream (one line)")
    print(rule())
    print("  " + " ".join(hexstr[i:i+2] for i in range(0, len(hexstr), 2)))

    # ---- safety gate: never emit writes past the user-memory region ----
    if not fits:
        print("\n" + rule())
        print("  !!  REFUSING to print write commands  !!")
        print(rule())
        print(f"  This vCard needs pages {START_PAGE}..{START_PAGE+pages-1}, but user")
        print(f"  memory on {chip} only runs {START_PAGE}..{last_user_page}.")
        print(f"  Pages {last_user_page+1}+ are lock/config/PWD/PACK - writing vCard")
        print(f"  data there can PERMANENTLY LOCK OR BRICK the tag.")
        print(f"  Trim {len(tlv) - capacity} byte(s) of fields, or use a bigger chip.")
        print(rule())
        return

    # ---- wrbl commands ----
    print("\n" + rule())
    print("  Proxmark3 commands")
    print(rule())
    page = START_PAGE
    for i in range(0, len(hexstr), 8):
        print(f"hf mfu wrbl -b {page} -d {hexstr[i:i+8]}")
        page += 1

    print("\n" + rule())
    print("  Verify with:  hf mfu ndefread   (or hf mfu dump)")
    print(rule())


if __name__ == "__main__":
    main()
