#include "run_length_encoding.h"

#include <ctype.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

/* A growable output buffer keeps encoding and decoding single-pass. */
struct output_buffer {
   char *data;
   size_t length;
   size_t capacity;
};

static int append_char(struct output_buffer *output, char value)
{
   if (output->length >= SIZE_MAX - 1)
      return 0;

   if (output->length + 1 >= output->capacity) {
      size_t new_capacity;
      if (output->capacity == 0)
         new_capacity = 16;
      else if (output->capacity > SIZE_MAX / 2)
         new_capacity = SIZE_MAX;
      else
         new_capacity = output->capacity * 2;
      char *new_data = realloc(output->data, new_capacity);
      if (new_data == NULL)
         return 0;
      output->data = new_data;
      output->capacity = new_capacity;
   }

   output->data[output->length++] = value;
   return 1;
}

static char *finish_output(struct output_buffer *output)
{
   if (!append_char(output, '\0')) {
      free(output->data);
      return NULL;
   }
   return output->data;
}

char *encode(const char *text)
{
   if (text == NULL)
      return NULL;

   struct output_buffer output = { NULL, 0, 0 };
   size_t index = 0;

   while (text[index] != '\0') {
      size_t run_length = 1;
      while (text[index + run_length] != '\0' &&
             text[index] == text[index + run_length])
         run_length++;

      if (run_length > 1) {
         char count[32];
         int written = snprintf(count, sizeof count, "%zu", run_length);
         if (written < 0 || (size_t) written >= sizeof count) {
            free(output.data);
            return NULL;
         }
         for (int digit = 0; digit < written; digit++) {
            if (!append_char(&output, count[digit])) {
               free(output.data);
               return NULL;
            }
         }
      }

      if (!append_char(&output, text[index])) {
         free(output.data);
         return NULL;
      }
      index += run_length;
   }

   return finish_output(&output);
}

char *decode(const char *data)
{
   if (data == NULL)
      return NULL;

   struct output_buffer output = { NULL, 0, 0 };
   size_t index = 0;

   while (data[index] != '\0') {
      size_t repeat = 0;
      int has_count = 0;

      while (isdigit((unsigned char) data[index])) {
         has_count = 1;
         unsigned int digit = (unsigned int) (data[index] - '0');
         if (repeat > (SIZE_MAX - digit) / 10) {
            free(output.data);
            return NULL;
         }
         repeat = repeat * 10 + digit;
         index++;
      }

      if (data[index] == '\0') {
         free(output.data);
         return NULL;
      }

      if (!has_count)
         repeat = 1;

      char value = data[index++];
      for (size_t copy = 0; copy < repeat; copy++) {
         if (!append_char(&output, value)) {
            free(output.data);
            return NULL;
         }
      }
   }

   return finish_output(&output);
}
