class DocumentValidator:
    def validate_page_count(self, page_count):
        if page_count > 0:
            return True
        else:
            return False
        