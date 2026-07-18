# vcard2ndef

A small Python script that turns your contact details into the exact commands
needed to write a digital business card (a vCard) onto an NFC tag using a
Proxmark3.

You answer a few questions (name, phone, URL, and a few optional extras), and
it prints:

1. The vCard text it built.
2. A summary, including whether it fits on your tag.
3. The full byte stream in one line.
4. The `hf mfu wrbl` commands, ready to copy and paste into the Proxmark3 client.

When someone taps the tag with their phone, they get a contact card they can
save, with your name, number, and website already filled in.

## What you need

* Python 3 (no extra libraries).
* A Proxmark3 with the Iceman firmware.
* A writable NFC tag from the NTAG21x family (NTAG213, 215, or 216).

## How to run it

```
python3 vcard2ndef.py
```

Answer each prompt. Press Enter to skip any field you do not want. That is it.

## Example

```
First name    : Alex
Last name     : Barro
Phone number  : +1 278-911-0021
URL           : https://r3d0t.github.io/
```

The script then prints the write commands. Paste them into the Proxmark3
client one block at a time or all at once.

## Checking your work

After writing, confirm it on the Proxmark3:

```
hf mfu ndefread
```

or look at the raw memory:

```
hf mfu dump
```

Then tap the tag to a phone. It should offer to save the contact.

## Fields you can fill in

* First name and last name
* Phone number
* URL
* Email (optional)
* Organization (optional)
* Job title (optional)
* Note (optional)

The more fields you add, the more space the card uses.

## About tag space

Each tag holds a limited amount of data:

* NTAG213: 144 bytes
* NTAG215: 504 bytes
* NTAG216: 888 bytes

If your card is too big for the tag, the script stops and tells you to trim a
field or use a larger tag. This is on purpose. Writing past the user area of
the tag can hit the lock and password pages, which can lock the tag for good.
The script will never hand you commands that do that.

## A quick note

Phone apps like NFC Tools can write vCards too, without any of this. This
script exists for people who want to use a Proxmark3 and see exactly what
lands on the tag, byte by byte.
