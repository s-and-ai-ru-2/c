#include <stdlib.h>
#include "binary_search_tree.h"

node_t *build_tree(int *tree_data, size_t tree_data_len)
{
   if (tree_data == NULL)
      return NULL;

   node_t *root = NULL;
   for (size_t i = 0; i < tree_data_len; i++) {
      node_t **link = &root;
      while (*link)
         link = tree_data[i] <= (*link)->data ? &(*link)->left : &(*link)->right;
      *link = calloc(1, sizeof(**link));
      if (!*link) {
         free_tree(root);
         return NULL;
      }
      (*link)->data = tree_data[i];
   }
   return root;
}

void free_tree(node_t *tree)
{
   if (!tree)
      return;
   free_tree(tree->left);
   free_tree(tree->right);
   free(tree);
}

/* Morris traversal: counts nodes, and stores them if out is not NULL */
static size_t walk(node_t *cur, int *out)
{
   size_t n = 0;
   while (cur) {
      if (cur->left) {
         node_t *pred = cur->left;
         while (pred->right && pred->right != cur)
            pred = pred->right;
         if (!pred->right) {
            pred->right = cur;
            cur = cur->left;
            continue;
         }
         pred->right = NULL;
      }
      if (out)
         out[n] = cur->data;
      n++;
      cur = cur->right;
   }
   return n;
}

int *sorted_data(node_t *tree)
{
   size_t n = walk(tree, NULL);
   if (n == 0)
      return NULL;
   int *out = malloc(n * sizeof(*out));
   if (out)
      walk(tree, out);
   return out;
}
