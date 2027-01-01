/** What can go wrong, named so that an app can tell one problem from another. */

/** Every error Tekmor raises on purpose, besides TypeError and RangeError. */
export class TekmorError extends Error {
  name = "TekmorError";
}

/** The items cannot be made into a menu, such as two items with one ID. */
export class CatalogError extends TekmorError {
  name = "CatalogError";
}
/** A saved menu is damaged, too new, or made with another embedding model. */
export class SavedMenuError extends TekmorError {
  name = "SavedMenuError";
}
/** The model could not be reached or did not answer. */
export class ModelError extends TekmorError {
  name = "ModelError";
}
/** The model answered, but not with something usable. */
export class UnusableReplyError extends ModelError {
  name = "UnusableReplyError";
}
/** The model declined. Asking the same thing again will not help. */
export class RefusalError extends UnusableReplyError {
  name = "RefusalError";
}
/** The reply hit its length limit. */
export class TooLongError extends UnusableReplyError {
  name = "TooLongError";
}
/** The prompt is too long for the model. */
export class ContextFullError extends UnusableReplyError {
  name = "ContextFullError";
}
/** The reply was not the JSON that was asked for. */
export class GarbledReplyError extends UnusableReplyError {
  name = "GarbledReplyError";
}

// The core knows each kind by a name, which must not change when an app's code is made smaller.
const KINDS = {
  TekmorError,
  CatalogError,
  SavedMenuError,
  ModelError,
  RefusalError,
  TooLongError,
  ContextFullError,
  GarbledReplyError,
  TypeError,
  RangeError,
};

/** The error that the core speaks of. */
export function errorOf([kind, message]) {
  return new (KINDS[kind] ?? TekmorError)(message);
}

/** What the core calls this error of a model, also when it is one of an app's own kinds. */
export function kindOf(error) {
  for (const name of ["RefusalError", "TooLongError", "ContextFullError", "GarbledReplyError"]) {
    if (error instanceof KINDS[name]) return name;
  }
  return error instanceof UnusableReplyError ? "RefusalError" : "ModelError";
}
