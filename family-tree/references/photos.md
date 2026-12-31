# Photos and faces

Applies when the user has a photo library with face recognition (for example a self-hosted Immich).

## Getting photos
- Immich API (user's own key, never echoed): `/api/people` (named people), `/api/search/metadata`
  with `personIds` (+ `rating` for the user's best), `/api/search/smart` (CLIP text, e.g. "old black and white
  photo"), `/api/assets/{id}/thumbnail?size=preview|fullsize`.
- Old scanned photos are the best source for great-grandparents: search smart for old/black-and-white/sepia,
  then show the user the candidates. **Only the user identifies people**; a face match only suggests.

## Face matching (read-only SQL)
- Tables: `person` (name), `asset_face` (personId, assetId, bbox, deletedAt), `face_search` (faceId, embedding,
  pgvector; `<=>` = cosine distance).
- Centroid per named person = mean of their face embeddings. Similarity between two people = cosine of
  centroids; an unknown face in an old photo vs each centroid gives "≈ Rosa 0.35" hints.
- Show resemblance as "face resemblance in photos, not DNA", with an unrelated person (the partner) as
  the reference baseline.

## Aligned faces for comparison
- Mark eyes and mouth per portrait (normalised coords), warp so eyes land at fixed points
  (e.g. (0.31,0.43) and (0.69,0.43) in a 360x450 crop). Then half-and-half (clip-path at a slider %),
  blend (opacity slider) and side by side line up.
- Each pair gets a short "what you see" note (jaw, brows, nose), written from looking at the pair.
- Relation labels must be relative to the current centre, not always to the user.

## Picking a portrait
- Rank candidates (rating, sharpness, frontal, light), make a numbered contact sheet of 20, open it for the
  user, use the number they give. Crop portrait 4:5 from the fullsize image, face in the upper third.
