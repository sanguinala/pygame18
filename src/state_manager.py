class StateManager:

    def __init__(self):
        self._states = {}
        self._current = None

    def add(self, name, state):
        self._states[name] = state

    def get(self, name):
        return self._states[name]

    def change(self, name, **params):
        self._current = self._states[name]
        self._current.enter(**params)

    def handle_event(self, event):
        if self._current is not None:
            self._current.handle_event(event)

    def update(self, dt):
        if self._current is not None:
            self._current.update(dt)

    def draw(self, surface):
        if self._current is not None:
            self._current.draw(surface)
