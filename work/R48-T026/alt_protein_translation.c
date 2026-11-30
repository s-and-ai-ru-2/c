#include <string.h>
#include "protein_translation.h"

enum { codon_length = 3, nucleotide_count = 4, lookup_size = 64 };

typedef struct {
   bool known;
   bool stop;
   amino_acid_t amino_acid;
} codon_entry_t;

static codon_entry_t lookup_table[lookup_size];
static bool lookup_table_ready = false;

static int nucleotide_index(char base)
{
   switch (base) {
      case 'A':
         return 0;
      case 'U':
         return 1;
      case 'C':
         return 2;
      case 'G':
         return 3;
      default:
         return -1;
   }
}

static size_t codon_index(int a, int b, int c)
{
   return (size_t)((a * nucleotide_count + b) * nucleotide_count + c);
}

static void set_entry(const char *codon, bool stop, amino_acid_t amino_acid)
{
   size_t index = codon_index(nucleotide_index(codon[0]),
                               nucleotide_index(codon[1]),
                               nucleotide_index(codon[2]));
   lookup_table[index].known = true;
   lookup_table[index].stop = stop;
   lookup_table[index].amino_acid = amino_acid;
}

static void build_lookup_table(void)
{
   memset(lookup_table, 0, sizeof(lookup_table));
   set_entry("AUG", false, Methionine);
   set_entry("UUU", false, Phenylalanine);
   set_entry("UUC", false, Phenylalanine);
   set_entry("UUA", false, Leucine);
   set_entry("UUG", false, Leucine);
   set_entry("UCU", false, Serine);
   set_entry("UCC", false, Serine);
   set_entry("UCA", false, Serine);
   set_entry("UCG", false, Serine);
   set_entry("UAU", false, Tyrosine);
   set_entry("UAC", false, Tyrosine);
   set_entry("UGU", false, Cysteine);
   set_entry("UGC", false, Cysteine);
   set_entry("UGG", false, Tryptophan);
   set_entry("UAA", true, 0);
   set_entry("UAG", true, 0);
   set_entry("UGA", true, 0);
   lookup_table_ready = true;
}

protein_t protein(const char *const rna)
{
   if (!lookup_table_ready) {
      build_lookup_table();
   }

   protein_t result = { .valid = true, .count = 0 };
   size_t rna_length = strlen(rna);

   for (size_t i = 0; i < rna_length; i += codon_length) {
      if (rna_length - i < (size_t)codon_length) {
         result.valid = false;
         return result;
      }

      int a = nucleotide_index(rna[i]);
      int b = nucleotide_index(rna[i + 1]);
      int c = nucleotide_index(rna[i + 2]);

      if (a < 0 || b < 0 || c < 0) {
         result.valid = false;
         return result;
      }

      codon_entry_t entry = lookup_table[codon_index(a, b, c)];

      if (!entry.known) {
         result.valid = false;
         return result;
      }
      if (entry.stop) {
         return result;
      }

      result.amino_acids[result.count++] = entry.amino_acid;
   }

   return result;
}
