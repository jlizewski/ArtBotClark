import sys

from PyQt5.QtWidgets import QApplication

from artbotclark.poster_splitter.poster_splitter_window import PosterSplitterWindow


def main():
    app = QApplication(sys.argv)
    window = PosterSplitterWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
