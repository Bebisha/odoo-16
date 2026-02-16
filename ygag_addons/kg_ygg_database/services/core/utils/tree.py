class Node:

    def __init__(self, children=None):
        self._children = children[:] if children else []

    def __len__(self):
        return len(self._children)

    def __bool__(self):
        return bool(self._children)

    def __contains__(self, other):
        return other in self._children

    def __repr__(self):
        return "<%s: %s>" % (self.__class__.__name__, self._children)

    def add(self, node):
        self._children.append(node)

    def run(self):
        for child in self._children:
            child.run()
