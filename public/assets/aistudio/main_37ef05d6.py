from kivy.app import App

from main import MainWorkspace


class MotorDiagramApp(App):
    def build(self):
        self.title = "Motor Diagram App"
        return MainWorkspace()


if __name__ == "__main__":
    MotorDiagramApp().run()
