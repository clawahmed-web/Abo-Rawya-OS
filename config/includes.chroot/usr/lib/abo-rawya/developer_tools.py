from dataclasses import dataclass
from shutil import which
@dataclass(frozen=True)
class Tool:
    name:str
    command:str
    package:str
    purpose:str
TOOLS={t.name:t for t in (
    Tool("Terminal","konsole","konsole","Shell"),
    Tool("Text editor","kate","kate","Source editing"),
    Tool("Python","python3","python3","Interpreter"),
    Tool("Git","git","git","Version control"),
    Tool("C compiler","gcc","gcc","C"),
    Tool("C++ compiler","g++","g++","C++"),
    Tool("Java compiler","javac","default-jdk","Java"),
    Tool("SQLite","sqlite3","sqlite3","SQL"),
    Tool("VS Code","code","External optional","IDE"),
    Tool("Android Studio","studio","External optional","Android IDE"),
    Tool("Qt Creator","qtcreator","qtcreator","Qt IDE"),
    Tool("PyCharm","pycharm","External optional","Python IDE"),
    Tool("IntelliJ IDEA","idea","External optional","JVM IDE"),
)}
def availability(finder=which):
    return {name:bool(finder(tool.command)) for name,tool in TOOLS.items()}
def launch_plan(name,finder=which):
    tool=TOOLS.get(name)
    if tool is None:raise ValueError("Unknown tool")
    exe=finder(tool.command)
    if not exe:raise FileNotFoundError(tool.command)
    # CLI tools need a visible terminal.
    if name in ("Python","Git","C compiler","C++ compiler","Java compiler","SQLite"):
        terminal=finder("konsole")
        if not terminal:raise FileNotFoundError("konsole")
        args=[exe] if name in ("Python","SQLite") else [exe,"--version"]
        return terminal,["--hold","-e",*args]
    return exe,[]
