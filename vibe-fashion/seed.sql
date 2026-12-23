-- Supabase SQL Editor에서 테이블 생성 후 실행하세요.
-- categories와 products가 비어 있을 때 한 번만 실행할 수 있습니다.
-- 카테고리 코드: 상의(top), 하의(bottom), 아우터(outer),
-- 원피스/세트(dress), 액세서리(acc), 가방(bag), 신발(shoes)
-- 기존 스키마에 코드 컬럼이 없으므로 코드는 저장하지 않습니다.
-- 이미지 URL과 옵션별 재고 10개는 예시입니다.
DO $$
DECLARE
  top_id bigint;
  bottom_id bigint;
  outer_id bigint;
  dress_id bigint;
  shirt_id uuid;
BEGIN
  IF EXISTS (SELECT 1 FROM public.categories)
     OR EXISTS (SELECT 1 FROM public.products) THEN
    RAISE EXCEPTION '초기 데이터는 categories와 products가 비어 있을 때만 입력할 수 있습니다.';
  END IF;

  INSERT INTO public.categories (name) VALUES ('상의') RETURNING id INTO top_id;
  INSERT INTO public.categories (name) VALUES ('하의') RETURNING id INTO bottom_id;
  INSERT INTO public.categories (name) VALUES ('아우터') RETURNING id INTO outer_id;
  INSERT INTO public.categories (name) VALUES ('원피스/세트') RETURNING id INTO dress_id;
  INSERT INTO public.categories (name) VALUES ('액세서리'), ('가방'), ('신발');

  INSERT INTO public.products (category_id, name, price, sale_price, is_featured, thumbnail_url)
  VALUES (top_id, '베이직 크롭 티셔츠', 29900, 19900, true, 'https://picsum.photos/seed/vibe-shirt/600/600')
  RETURNING id INTO shirt_id;

  INSERT INTO public.products (category_id, name, price, sale_price, is_featured, thumbnail_url)
  VALUES
    (bottom_id, '와이드 데님 팬츠', 39900, NULL, true, 'https://picsum.photos/seed/vibe-pants/600/600'),
    (outer_id, '오버핏 코튼 자켓', 59900, NULL, true, 'https://picsum.photos/seed/vibe-jacket/600/600'),
    (dress_id, '플로럴 미디 원피스', 45900, NULL, true, 'https://picsum.photos/seed/vibe-dress/600/600');

  INSERT INTO public.product_options (product_id, color, size, stock, additional_price)
  SELECT shirt_id, colors.color, sizes.size, 10, 0
  FROM (VALUES ('블랙'), ('화이트'), ('베이지')) AS colors(color)
  CROSS JOIN (VALUES ('S'), ('M'), ('L')) AS sizes(size);
END $$;

-- 판매가 조회 시 sale_price가 NULL이면 price를 사용합니다.
-- SELECT name, COALESCE(sale_price, price) AS selling_price FROM public.products;
