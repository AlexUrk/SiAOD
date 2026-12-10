"""Бинарное дерево поиска без повторяющихся ключей."""

from __future__ import annotations

from collections import deque


class Node:
    """Узел дерева с целочисленным ключом."""

    __slots__ = ("key", "left", "right")

    def __init__(self, key: int) -> None:
        self.key = key
        self.left: Node | None = None
        self.right: Node | None = None


class BST:
    """BST со строгим порядком ключей: left < node < right."""

    def __init__(self) -> None:
        self.root: Node | None = None

    def insert(self, key: int) -> None:
        if self.root is None:
            self.root = Node(key)
            return
        node = self.root
        while True:
            if key == node.key:
                return
            if key < node.key:
                if node.left is None:
                    node.left = Node(key)
                    return
                node = node.left
            else:
                if node.right is None:
                    node.right = Node(key)
                    return
                node = node.right

    def search(self, key: int) -> bool:
        node = self.root
        while node is not None:
            if key == node.key:
                return True
            node = node.left if key < node.key else node.right
        return False

    def delete(self, key: int) -> None:
        parent: Node | None = None
        node = self.root
        while node is not None and node.key != key:
            parent = node
            node = node.left if key < node.key else node.right
        if node is None:
            return

        if node.left is not None and node.right is not None:
            successor_parent = node
            successor = node.right
            while successor.left is not None:
                successor_parent = successor
                successor = successor.left
            node.key = successor.key
            parent, node = successor_parent, successor

        child = node.left if node.left is not None else node.right
        if parent is None:
            self.root = child
        elif parent.left is node:
            parent.left = child
        else:
            parent.right = child

    def in_order(self) -> list[int]:
        result: list[int] = []

        def visit(node: Node | None) -> None:
            if node is not None:
                visit(node.left)
                result.append(node.key)
                visit(node.right)

        visit(self.root)
        return result

    def pre_order(self) -> list[int]:
        result: list[int] = []

        def visit(node: Node | None) -> None:
            if node is not None:
                result.append(node.key)
                visit(node.left)
                visit(node.right)

        visit(self.root)
        return result

    def post_order(self) -> list[int]:
        result: list[int] = []

        def visit(node: Node | None) -> None:
            if node is not None:
                visit(node.left)
                visit(node.right)
                result.append(node.key)

        visit(self.root)
        return result

    def level_order(self) -> list[int]:
        if self.root is None:
            return []
        result: list[int] = []
        queue = deque([self.root])
        while queue:
            node = queue.popleft()
            result.append(node.key)
            if node.left is not None:
                queue.append(node.left)
            if node.right is not None:
                queue.append(node.right)
        return result

    def height(self) -> int:
        if self.root is None:
            return -1
        queue = deque([(self.root, 0)])
        height = 0
        while queue:
            node, depth = queue.popleft()
            height = depth
            if node.left is not None:
                queue.append((node.left, depth + 1))
            if node.right is not None:
                queue.append((node.right, depth + 1))
        return height

    def size(self) -> int:
        if self.root is None:
            return 0
        count = 0
        stack = [self.root]
        while stack:
            node = stack.pop()
            count += 1
            if node.left is not None:
                stack.append(node.left)
            if node.right is not None:
                stack.append(node.right)
        return count

    def check_invariant(self) -> bool:
        """Проверка ограничений всего поддерева, а не только соседей."""
        stack = [(self.root, None, None)]
        while stack:
            node, lo, hi = stack.pop()
            if node is None:
                continue
            if (lo is not None and node.key <= lo) or (hi is not None and node.key >= hi):
                return False
            stack.append((node.right, node.key, hi))
            stack.append((node.left, lo, node.key))
        return True
