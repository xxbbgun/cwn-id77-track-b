#!/usr/bin/env python3
"""ล็อกอิน modal.com ครั้งเดียวในเบราว์เซอร์ที่มองเห็น แล้วเก็บ Playwright storage state ไว้ "นอก repo"
(~/.hw77b/modal-storage-state.json) ให้ server.py ใช้จับภาพหน้า sandbox ในช่อง ④ และใช้อัด back-check
ห้าม commit และห้ามคัดลอกขึ้นเครื่อง GPU

    python login_modal.py      # ล็อกอินด้วยมือ แล้วกด Enter ที่ terminal นี้
"""
import os

from playwright.sync_api import sync_playwright

OUT = os.path.expanduser(os.environ.get("MODAL_STATE", "~/.hw77b/modal-storage-state.json"))

if __name__ == "__main__":
    os.makedirs(os.path.dirname(OUT), mode=0o700, exist_ok=True)
    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=False)
        ctx = br.new_context(viewport={"width": 1280, "height": 800})
        ctx.new_page().goto("https://modal.com/login")
        input("ล็อกอิน Modal ในหน้าต่างเบราว์เซอร์ เปิดหน้า Apps แล้วกด Enter ที่นี่… ")
        ctx.storage_state(path=OUT)
        os.chmod(OUT, 0o600)
        br.close()
    print(f"saved {OUT}")
