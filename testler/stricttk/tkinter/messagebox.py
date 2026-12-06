LOG=[]
def showerror(*a,**k): LOG.append(("error",a))
def showinfo(*a,**k): LOG.append(("info",a))
def askyesno(*a,**k): LOG.append(("ask",a)); return False
