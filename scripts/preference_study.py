"""Offline study. Preview is the safe default. Only explicit submission writes votes."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import tkinter as tk
from tkinter import messagebox
from uuid import uuid4
from PIL import Image, ImageTk, ImageOps

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/"results/combined"
OPTIONS = ("original","crop","enhance","crop_first")
VOTES = ROOT/"results/preferences"


def protocol():
    raw=(BASE/"protocol.json").read_bytes()
    ids=json.loads(raw)["sample"]
    if len(set(ids))!=12 or len(ids)!=12:
        raise ValueError("Expected 12 distinct photographs")
    h=hashlib.sha256(raw)
    for key in ids:
        for method in OPTIONS:
            h.update((BASE/key/(method+".png")).read_bytes())
    return ids,h.hexdigest()


def schedule(ids,rng):
    # Balanced positions within each four-trial block, hidden from participants.
    ids=list(ids)
    rng.shuffle(ids)
    trials=[]
    for i in range(0,len(ids),4):
        base=list(OPTIONS)
        rng.shuffle(base)
        shifts=list(range(4))
        rng.shuffle(shifts)
        positions=list(range(4))
        rng.shuffle(positions)
        for key,shift in zip(ids[i:i+4],shifts):
            trials.append(dict(id=key,order=[base[(q+shift)%4] for q in positions]))
    return trials


def save(trials,version,folder=VOTES):
    if len(trials)!=12 or any("choice" not in t for t in trials):
        raise ValueError("Incomplete session")
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/(uuid4().hex+".json")
    with path.open("x") as f:
        json.dump(dict(version=version,trials=trials),f,indent=2)


class Study:
    def __init__(self,root,live):
        self.root,self.live=root,live
        self.ids,self.version=protocol()
        self.trials=schedule(self.ids,random.SystemRandom())
        self.index=0
        root.title("Photo preference study" if live else "Practice • No responses saved")
        root.configure(bg="#102539")
        root.geometry(f"{int(root.winfo_screenwidth()*.91)}x{int(root.winfo_screenheight()*.84)}")
        self.title=tk.Label(root,bg="#102539",fg="#9fead7",font=("Microsoft YaHei",15))
        self.title.pack(pady=7)
        self.body=tk.Frame(root,bg="#102539")
        self.body.pack(expand=True,fill="both",padx=12)
        self.foot=tk.Frame(root,bg="#102539")
        self.foot.pack(pady=8)
        self.title.config(text="照片偏好研究  /  Photo preference study" if live else "练习模式 · 不保存  /  Practice only")
        text=("每组选择你最喜欢的一张，考虑构图、明暗和颜色。共 12 组，可跳过。\n"
              "参与自愿。提交前可关闭退出，不会保存。提交后仅在本机保存匿名选择与展示顺序。\n"
              "Choose the photo you prefer overall, considering framing, light and color.\n"
              "12 sets. Participation is voluntary. Skip any question or close before submitting.\n"
              "Only anonymous choices and display order are stored locally on submission.")
        tk.Label(self.body,text=text,bg="#102539",fg="white",font=("Microsoft YaHei",12),
                 wraplength=int(root.winfo_screenwidth()*.8)).pack(expand=True)
        self.button("同意并开始 / Agree and start" if live else "练习 / Practice",self.show)

    def button(self,text,fn):
        tk.Button(self.foot,text=text,command=fn,padx=14,pady=4).pack(side="left",padx=6)

    def clear(self):
        for parent in (self.body,self.foot):
            for child in parent.winfo_children():
                child.destroy()

    def show(self):
        self.clear()
        trial=self.trials[self.index]
        self.pick=trial.get("choice","")
        self.title.config(text=("" if self.live else "[练习] ")+f"{self.index+1} / 12     哪张照片最好看？  Which photo do you prefer?")
        self.buttons={}
        self.pics=[]
        self.button("上一组 / Back",self.back)
        self.button("跳过 / Skip",lambda:self.select(None))
        self.button("下一组 / Next" if self.index<11 else ("提交 / Submit" if self.live else "结束练习 / Finish"),self.next)
        self.root.update_idletasks()
        size=(max(60,self.body.winfo_width()//2-24),max(60,self.body.winfo_height()//2-24))
        for i,method in enumerate(trial["order"]):
            with Image.open(BASE/trial["id"]/(method+".png")) as im:
                # Same pixel budget for each view, original aspect ratio preserved.
                thumb=ImageOps.pad(im,size,method=Image.Resampling.LANCZOS,color="#091825")
                self.pics.append(ImageTk.PhotoImage(thumb))
            btn=tk.Button(self.body,image=self.pics[-1],relief="flat",borderwidth=4,
                          command=lambda m=method:self.select(m))
            btn.place(relx=(i%2)/2,rely=(i//2)/2,relwidth=.5,relheight=.5)
            self.buttons[method]=btn
        self.select(self.pick)

    def select(self,value):
        self.pick=value
        for method,b in self.buttons.items():
            color="#4cefad" if value==method else "#102539"
            b.config(bg=color,activebackground=color)
        self.foot.winfo_children()[1].config(text="✓ 跳过 / Skip" if value is None else "跳过 / Skip")

    def back(self):
        if self.index:
            self.index-=1
            self.show()

    def next(self):
        if self.pick=="":
            messagebox.showinfo("选择 / Choose","请选择图片或跳过。 Choose an image or skip.")
            return
        self.trials[self.index]["choice"]=self.pick
        if self.index<11:
            self.index+=1
            self.show()
        elif not self.live:
            self.root.destroy()
        elif messagebox.askyesno("提交 / Submit","确认匿名提交？ Submit these anonymous choices?"):
            save(self.trials,self.version)
            messagebox.showinfo("完成 / Done","谢谢！ Thank you!")
            self.root.destroy()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--collect",action="store_true")
    args=parser.parse_args()
    root=tk.Tk()
    Study(root,args.collect)
    root.mainloop()
