# Copies the whole build context, so that a test can list it (Spec 003 AC-4).
FROM scratch
COPY . /
