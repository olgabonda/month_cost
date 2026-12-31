DROP TABLE IF EXISTS categories;

CREATE TABLE categories (
    item_name TEXT PRIMARY KEY,
    category TEXT NOT NULL
);

INSERT INTO categories (item_name, category)
SELECT DISTINCT 
    item_name, 
    category
FROM prices
WHERE item_name IS NOT NULL;

INSERT OR IGNORE INTO categories (item_name, category) VALUES 
    ('Vitamins', 'Medicine'),
    ('Batteries', 'Electronics'),
	('Cream', 'Cosmetics'),
	('Pet food', 'Pets'),
	('Pool', 'Sports'),
	('Cinema', 'Hpbby'),
	('Internet', 'Utilities');
	
--Які покупки були зроблені після 25 листопада?	
--2026-12-29	Fish	2.0	kg
--2026-11-28	Dairy	2.0	pcs
--2026-11-28	Snacks	2.0	packs
--2026-11-26	Fruits	1.5	kg
--2026-11-25	Meat	2.0	kg

	SELECT 
    date, 
    item_name, 
    quantity, 
    unit
FROM purchases
WHERE date >= '2026-11-25'
ORDER BY date DESC;


-- Які товари відносяться до категорій: засоби гігієни, косметика?
--Cleaning supplies	Hygiene
--Cream	Cosmetics
--Personal hygiene	Hygiene
--Shampoo	Hygiene
--Washing powder	Hygiene

SELECT 
    item_name, 
    category
FROM categories
WHERE category IN ('Hygiene', 'Cosmetics')
ORDER BY item_name ASC;

-- Які найдорожчі чотири продукти в категорії Їжа?
--Nuts	320.0
--Fish	240.0
--Meat	195.0
--Fats	75.0

SELECT 
    item_name, 
    unit_price_uah
FROM prices
WHERE category = 'Groceries'
ORDER BY unit_price_uah DESC
LIMIT 4;

--В яких місяцях купувались три найдорожчі продукти?
--      price    oct    nov     dec     total
--Nuts	320.0	 0	    160.0	0	    160.0
--Fish	240.0	288.0	 0	   480.0	768.0
--Meat	195.0	292.5	390.0	0	    682.5

SELECT 
    p.item_name,
    pr.unit_price_uah,
    SUM(CASE WHEN substr(p.date, 1, 7) = '2026-10' THEN p.quantity * pr.unit_price_uah ELSE 0 END) AS oct_exp,
    SUM(CASE WHEN substr(p.date, 1, 7) = '2026-11' THEN p.quantity * pr.unit_price_uah ELSE 0 END) AS nov_exp,
    SUM(CASE WHEN substr(p.date, 1, 7) = '2026-12' THEN p.quantity * pr.unit_price_uah ELSE 0 END) AS dec_exp,
    SUM(p.quantity * pr.unit_price_uah) AS total_spent_uah
FROM purchases p
INNER JOIN prices pr ON p.item_name = pr.item_name
WHERE p.category = 'Groceries'
GROUP BY p.item_name, pr.unit_price_uah
ORDER BY pr.unit_price_uah DESC
LIMIT 3;

--Які товари і з яких категорій не купувались?
--Cream	Cosmetics
--Batteries	Electronics
--Cinema	Hpbby
--Vitamins	Medicine
--Pet food	Pets
--Pool	Sports
--Internet	Utilities

SELECT 
    c.item_name,
    c.category
FROM categories c
LEFT JOIN purchases p ON c.item_name = p.item_name
WHERE p.item_name IS NULL
ORDER BY c.category, c.item_name;


--В якій категорії витрати в листопаді були більше 100грн?
--Clothing		2250.0
--Groceries  	1538.5


SELECT 
    c.category,
    COUNT(p.item_name) AS nov_purchases_count,
    SUM(p.quantity * pr.unit_price_uah) AS nov_spent_uah
FROM purchases p
INNER JOIN categories c ON p.item_name = c.item_name
INNER JOIN prices pr ON p.item_name = pr.item_name
WHERE p.date BETWEEN '2026-11-01' AND '2026-11-30'
GROUP BY c.category
HAVING SUM(p.quantity * pr.unit_price_uah) > 1000
ORDER BY nov_spent_uah DESC;


