"""
A window with a text box and a prompt, used by lab 3 and lab 6. Both labs have
their own copy of this file, so that every lab can run on its own.
"""

import tkinter as tk


class MainWindow:
    """
    GUI window with a prompt. The program that uses it has to call update() in
    a loop, and can ask for the input of the user with getline().
    """

    def __init__(self):
        """
        Creates the window.
        """
        # set initial state
        self._root = tk.Tk()
        self._quitstate = False
        self._line = ""
        # make frame
        frame = tk.Frame(self._root)
        frame.pack(fill=tk.BOTH)
        # make textbox with scrollbar
        scrolly = tk.Scrollbar(frame)
        scrolly.pack(side=tk.RIGHT, fill=tk.Y)
        self._txtlog = tk.Text(frame)
        self._txtlog.config(width=80, height=24)
        self._txtlog.config(state="disabled")
        self._txtlog.pack(fill=tk.BOTH)
        scrolly.config(command=self._txtlog.yview)
        self._txtlog.config(yscrollcommand=scrolly.set)
        # make buttons
        self._prompt = tk.Entry(frame)
        self._prompt.pack(expand=1, fill=tk.X)
        self._prompt.focus_set()
        btnok = tk.Button(frame, text="OK", command=self.submit)
        btnclear = tk.Button(frame, text="CLEAR", command=self.clear)
        btnquit = tk.Button(frame, text="QUIT", fg="red", command=self.quit)
        btnok.pack(side=tk.RIGHT)
        btnclear.pack(side=tk.RIGHT)
        btnquit.pack(side=tk.LEFT)
        # assign key shortcuts
        self._root.bind("<Return>", lambda _: self.submit())
        self._root.bind("<Escape>", lambda _: self.quit())
        # closing the window has to stop the program, not only hide the window
        self._root.protocol("WM_DELETE_WINDOW", self.quit)

    def quit(self):
        """
        Makes the next update() return False, so that the program stops.
        """
        self._quitstate = True

    def submit(self):
        """
        Submits the prompt text and clears the prompt.
        """
        self._line = self._prompt.get()
        self._prompt.delete(0, tk.END)

    def getline(self):
        """
        Returns the last submitted text, and forgets it so that it is handled
        only once. Returns an empty string if nothing was submitted.
        """
        line, self._line = self._line, ""
        return line

    def write(self, text):
        """
        Writes a string to the text box.
        """
        # a disabled text box is read-only, also for the program itself
        self._txtlog.config(state="normal")
        self._txtlog.insert(tk.END, text)
        # scroll down to the new text
        self._txtlog.yview(tk.END)
        self._txtlog.config(state="disabled")

    def writeln(self, text):
        """
        Writes a string to the text box followed by a newline.
        """
        self.write(f"{text}\n")

    def clear(self):
        """
        Clears the text box.
        """
        self._txtlog.config(state="normal")
        # "1.0" is the start of the text: line 1, character 0
        self._txtlog.delete("1.0", tk.END)
        self._txtlog.config(state="disabled")

    def update(self):
        """
        Updates the window state.
        Returns True on success or False to indicate
        the application should quit.
        """
        if self._quitstate:
            return False
        self._root.update()
        return True


# Shows a window that repeats what you type, to test it without a network.
if __name__ == "__main__":
    w = MainWindow()
    while w.update():
        submitted = w.getline()
        if submitted:
            w.writeln(submitted)
