
## Choosing an approach

Each node stores a value and links to left and right children.
Values less than or equal to a node go left; larger values go right.

Example: insert `5, 3, 8, 3, 6`.
The first 3 goes left of 5, and the second goes left of that 3.
8 goes right of 5, and 6 goes left of 8.
Visiting left, node, right gives `3, 3, 5, 6, 8`.

Trade-off: recursion is easy to read, but its call stack grows with tree height, such as when input is already sorted.
Inserting with a loop uses constant extra space and simply follows one path.
Traversal can also use constant extra space, apart from the output, by creating temporary links.
It is harder to follow, does extra walking, must restore every link, and is unsafe if the tree is read concurrently.
