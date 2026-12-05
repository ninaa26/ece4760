// Protothreads "local continuations" for the Mac build.
//
// pt_cornell_rp2040_v1_4.h resumes a thread with `goto *label`. GCC (the
// Pico compiler) allows that in a thread that never yields; Apple's clang
// refuses it. These are the same macros plus one never-run label, so clang
// is happy. Defining __LC_ADDRLABELS_H__ makes the course header skip its own.
#define __LC_ADDRLABELS_H__
typedef void *lc_t;
#define LC_CONCAT2(s1, s2) s1##s2
#define LC_CONCAT(s1, s2) LC_CONCAT2(s1, s2)
#define LC_INIT(s) s = NULL
#define LC_RESUME(s)                                              \
  do {                                                            \
    if (s != NULL) goto *s;                                       \
    if (0) { LC_CONCAT(LC_START, __LINE__): (s) = &&LC_CONCAT(LC_START, __LINE__); } \
  } while (0)
#define LC_SET(s)                                                 \
  do {                                                            \
    LC_CONCAT(LC_LABEL, __LINE__):                                \
    (s) = &&LC_CONCAT(LC_LABEL, __LINE__);                        \
  } while (0)
#define LC_END(s)
