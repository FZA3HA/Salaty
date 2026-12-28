"""اختبار تقسيم مؤقت: أقل تطبيق Kivy ممكن بنفس سلسلة الأدوات."""

from kivy.app import App
from kivy.uix.label import Label


class TestApp(App):
    def build(self):
        self.title = "SalatyTest"
        return Label(
            text="Salaty test works",
            font_size=40,
            color=(0.9, 0.75, 0.47, 1),
            halign="center",
            valign="middle",
        )


if __name__ == "__main__":
    TestApp().run()
